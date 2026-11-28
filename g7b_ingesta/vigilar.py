# [REVISION 2026-11-27] Disparadores: revisa cada fuente vigilable segun su frecuencia y lanza la extraccion (directa, Zyte o descarga).
# Estado en control/sensores.json; bitacora en control/vigilancia/.
"""Disparadores: revisa cada fuente vigilable cuando le toca y lanza su extracción solo si hay algo nuevo.

    python -m g7b_ingesta.vigilar                 # lo que toca según frecuencia_horas
    python -m g7b_ingesta.vigilar --fuente arxiv-cs-gr --forzar
    python -m g7b_ingesta.vigilar --simulacro     # revisa, pero no escribe ni lanza nada

Extractor por fuente:
    directo   lo que trae el sensor va a bronce/<fuente>/<fecha>/ (feeds y API)
    zyte      lanza la araña "paginas" en Zyte con las URLs (sus resultados llegan a bronce con zyte_a_lago)
    descarga  descarga cada URL (PDF) a bronce/<fuente>/<fecha>/

Estado en control/sensores.json; bitácora de cada corrida en control/vigilancia/<fecha>.jsonl.gz.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone

from g7b_lago import Lago, ruta_bronce

from . import catalogo as cat
from . import red
from .red import NO_PERMITIDO
from .sensores import SENSORES

ESTADO = "control/sensores.json"
DESCARGA_MAX_MB = 50


def _ahora():
    """Hora actual en UTC."""
    return datetime.now(timezone.utc)


def toca(fuente, estado, ahora):
    """True si la fuente ya cumplio su frecuencia_horas desde la ultima revision."""
    ultimo = estado.get("ultima_revision")
    if not ultimo:
        return True
    return ahora - datetime.fromisoformat(ultimo) >= timedelta(hours=fuente["frecuencia_horas"])


def _procedencia(registro, fuente, detectado):
    """Agrega el bloque _g7b (fuente, licencia, modo, fecha y huella) a un registro."""
    return {**registro, "fuente": fuente["id"], "_g7b": {
        "fuente": fuente["id"], "licencia": fuente["licencia"], "modo": fuente["modo"],
        "extraido_en": detectado, "huella": hashlib.sha256(
            json.dumps(registro, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()}}


def argumentos_zyte(fuente, urls, extra=None):
    """La araña y sus argumentos (Zyte los pasa como texto: listas y dicts van en JSON)."""
    zyte = fuente.get("zyte") or {}
    arana = zyte.get("arana", "paginas")
    if arana == "paginas":
        argumentos = {"urls": json.dumps(urls), "modo": fuente["modo"], "dominios": json.dumps(fuente["dominios"]),
                      "seguir": "1" if zyte.get("seguir") else "0", "prefijo": zyte.get("prefijo", ""),
                      "max_paginas": str(zyte.get("max_paginas", 200)), "programa": fuente.get("programa", ""),
                      "tipo_fuente": fuente.get("tipo", "")}
        for k in ("version", "temas", "prefijos_puente"):
            if k in zyte:
                argumentos[k] = zyte[k] if isinstance(zyte[k], str) else json.dumps(zyte[k])
    else:  # araña especializada: sabe qué recorrer; el sensor solo avisó que hubo cambios
        # Lo que diga el sensor (por ejemplo, qué versiones del manual cambiaron) manda sobre el catálogo.
        combinados = {**(zyte.get("argumentos") or {}), **(extra or {})}
        argumentos = {k: v if isinstance(v, str) else json.dumps(v) for k, v in combinados.items()}
    return arana, {"fuente": fuente["id"], **argumentos}


class TrabajoEnCurso(Exception):
    """Ya hay un trabajo de esa araña pendiente o corriendo en Zyte: no se lanza otro."""


def en_curso(proyecto, arana):
    """Claves de los trabajos de la araña que siguen pendientes o corriendo en Zyte."""
    jobs = proyecto.jobs
    activos = list(jobs.iter(state=["pending", "running"], meta=["spider"]))
    otra = {"blender_docs", "paginas"} - {arana}
    # [REVISION-BUG] (decidir) Con 2 o mas trabajos de OTRA arana tambien se bloquea esta: la regla mezcla 'una sola
    # unidad en Zyte' con 'no repetir la misma arana'. Documentar la intencion.
    if len(activos) < 2 and all(j.get("spider") in otra for j in activos):
        return []
    return [j["key"] for j in activos]


def lanzar_zyte(cliente, proyecto_id, fuente, urls, extra=None):
    """Lanza la arana en Zyte si no hay otro trabajo en curso; devuelve la clave del trabajo."""
    arana, argumentos = argumentos_zyte(fuente, urls, extra)
    proyecto = cliente.get_project(int(proyecto_id))
    # Sin esto, dos revisiones seguidas (o una forzada a mano) lanzaban dos recorridos del mismo manual.
    activos = en_curso(proyecto, arana)
    if activos:
        raise TrabajoEnCurso(", ".join(str(a) for a in activos))
    trabajo = proyecto.jobs.run(arana, job_args=argumentos)
    return getattr(trabajo, "key", str(trabajo))


def descargar(lago, fuente, urls, obtener, dia, detectado):
    """Descarga URLs (PDF) a bronce con su manifiesto."""
    guardados = []
    for url in urls:
        # [REVISION-OPTIMIZAR] El tope DESCARGA_MAX_MB se comprueba DESPUES de bajar todo a memoria (requests sin stream).
        r = obtener(url, {})
        if r.estado != 200:
            continue
        if len(r.contenido) > DESCARGA_MAX_MB * 1024 * 1024:
            continue
        huella = hashlib.sha256(r.contenido).hexdigest()
        tipo = r.cabeceras.get("content-type", "application/octet-stream").split(";")[0]
        extension = ".pdf" if "pdf" in tipo or url.lower().endswith(".pdf") else ".bin"
        ruta = ruta_bronce(fuente["id"], huella[:16] + extension, dia)
        lago.subir_bytes(ruta, r.contenido, tipo=tipo, metadatos={"url": url, "fuente": fuente["id"]})
        guardados.append({"url": url, "archivo": ruta, "tipo": tipo, "huella": huella})
    if guardados:
        lago.subir_jsonl_gz(ruta_bronce(fuente["id"], f"descargas-{int(_ahora().timestamp())}.jsonl.gz", dia),
                            (_procedencia(g, fuente, detectado) for g in guardados))
    return guardados


def vigilar(catalogo, lago, obtener=red.obtener, zyte=None, proyecto_id=None, solo=None, forzar=False,
            simulacro=False, ahora=None, salida=print):
    """Recorre las fuentes vigilables y devuelve la bitacora de la vuelta."""
    ahora = ahora or _ahora()
    estados = lago.leer_json(ESTADO, por_omision={}) or {}
    bitacora = []
    fuentes = [f for f in cat.vigilables(catalogo) if not solo or f["id"] == solo]
    if solo and not fuentes:
        raise ValueError(f"La fuente {solo} no existe o no es vigilable (activa y con licencia confirmada)")
    for fuente in fuentes:
        estado = estados.get(fuente["id"], {})
        if not forzar and not toca(fuente, estado, ahora):
            continue
        registro = {"fuente": fuente["id"], "cuando": ahora.isoformat(timespec="seconds")}
        try:
            tipo = fuente["sensor"]["tipo"]
            extra = {"ahora": ahora} if tipo in ("sphinx", "gitea_issues") else {}  # el refresco se cuenta con el reloj de la vuelta
            if tipo == "sphinx" and forzar and solo == fuente["id"]:
                extra["forzar_recorrido"] = True
            resultado, estado_nuevo = SENSORES[tipo](fuente, estado, obtener, **extra)
            registro.update({"nota": resultado["nota"], "urls": len(resultado["urls"]),
                             "registros": len(resultado["registros"])})
            detectado = ahora.isoformat(timespec="seconds")
            if simulacro:
                registro["accion"] = "simulacro"
            elif fuente["extractor"] == "directo" and resultado["registros"]:
                ruta = ruta_bronce(fuente["id"], f"{int(ahora.timestamp())}.jsonl.gz", ahora.date())
                lago.subir_jsonl_gz(ruta, (_procedencia(r, fuente, detectado) for r in resultado["registros"]),
                                    metadatos={"fuente": fuente["id"]})
                registro["accion"] = f"bronce: {ruta}"
            elif fuente["extractor"] == "zyte" and resultado["urls"]:
                if zyte is None:
                    raise RuntimeError("hay URLs para Zyte pero falta ZYTE_API_KEY")
                try:
                    clave = lanzar_zyte(zyte, proyecto_id, fuente, resultado["urls"], resultado.get("argumentos"))
                    registro["accion"] = f"zyte: trabajo {clave}"
                except TrabajoEnCurso as activos:
                    # No se guarda el estado nuevo: la próxima revisión vuelve a ver el cambio y
                    # lanza el recorrido cuando el trabajo anterior haya terminado.
                    registro["accion"] = f"zyte: ya hay un trabajo en curso ({activos}); no se lanza otro"
                    estado_nuevo = dict(estado)
            elif fuente["extractor"] == "descarga" and resultado["urls"]:
                guardados = descargar(lago, fuente, resultado["urls"], obtener, ahora.date(), detectado)
                registro["accion"] = f"descarga: {len(guardados)} archivos"
            else:
                registro["accion"] = "nada nuevo"
            if not simulacro:
                estado_nuevo["ultima_revision"] = ahora.isoformat(timespec="seconds")
                estado_nuevo.pop("ultimo_error", None)  # volvió a responder: el error viejo ya no cuenta
                estado_nuevo.pop("ultimo_error_en", None)
                estados[fuente["id"]] = estado_nuevo
        except Exception as error:  # una fuente rota no detiene a las demás
            if str(error) == f"HTTP {NO_PERMITIDO}":
                # El sitio no quiere al bot (robots.txt). Se respeta y se anota como omitida:
                # no es una falla del flujo y no debe poner en rojo la tarea cada 6 horas.
                registro["omitida"] = "robots.txt no lo permite"
                if not simulacro:
                    estado["omitida"] = registro["omitida"]
                    estado["ultima_revision"] = ahora.isoformat(timespec="seconds")
                    estado.pop("ultimo_error", None)
                    estado.pop("ultimo_error_en", None)
                    estados[fuente["id"]] = estado
            else:
                registro["error"] = f"{type(error).__name__}: {str(error)[:200]}"
                if not simulacro:
                    estado["ultimo_error"] = registro["error"]
                    estado["ultimo_error_en"] = ahora.isoformat(timespec="seconds")
                    estados[fuente["id"]] = estado
        bitacora.append(registro)
        salida(json.dumps(registro, ensure_ascii=False))
    if not simulacro and bitacora:
        lago.escribir_json(ESTADO, estados)
        lago.subir_jsonl_gz(f"control/vigilancia/{ahora.date().isoformat()}/{int(ahora.timestamp())}.jsonl.gz",
                            bitacora)
    return bitacora


def main(argv=None):
    """CLI de vigilar."""
    p = argparse.ArgumentParser(prog="vigilar")
    p.add_argument("--fuente", help="solo esta fuente")
    p.add_argument("--forzar", action="store_true", help="aunque no le toque por frecuencia")
    p.add_argument("--simulacro", action="store_true")
    o = p.parse_args(argv)
    zyte = None
    if os.environ.get("ZYTE_API_KEY"):
        from scrapinghub import ScrapinghubClient

        zyte = ScrapinghubClient(os.environ["ZYTE_API_KEY"])
    bitacora = vigilar(cat.cargar(), Lago.desde_entorno(), zyte=zyte,
                       # [REVISION-SEGURIDAD] (baja) Id de proyecto Zyte 883618 repetido en varios archivos (aqui, zyte_a_lago, herramientas).
                       proyecto_id=os.environ.get("ZYTE_PROJECT_ID", "883618"),
                       solo=o.fuente, forzar=o.forzar, simulacro=o.simulacro)
    if any("error" in b for b in bitacora):
        sys.exit(1)  # que la tarea programada se marque en rojo y avise


if __name__ == "__main__":
    main()
