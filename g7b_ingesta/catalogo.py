# [REVISION 2026-11-27] Carga y valida fuentes/catalogo.yml y fuentes/taxonomia.yml; filtros por destino, vigilancia y telemetria.
"""Catálogo de fuentes (fuentes/catalogo.yml) y taxonomía de preguntas (fuentes/taxonomia.yml)."""
import os

import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_CATALOGO = os.path.join(RAIZ, "fuentes", "catalogo.yml")
RUTA_TAXONOMIA = os.path.join(RAIZ, "fuentes", "taxonomia.yml")

OBLIGATORIOS = ("id", "nombre", "tipo", "licencia", "licencia_verificada", "modo", "preguntas",
                "sensor", "extractor", "frecuencia_horas", "dominios", "activa")
MODOS = {"texto_completo", "solo_metadatos", "agregados"}
SENSORES = {"sphinx", "gitea_issues", "atom", "rss", "pagina", "sitemap", "stackexchange", "discourse", "github_releases", "json_api",
            "externo"}
EXTRACTORES = {"directo", "zyte", "descarga", "externo", "telemetria"}
# Colectores del radar de telemetría (geodar telemetria). «pendiente»: la fuente existe pero aún no
# tiene colector (falta confirmar su licencia); no puede estar activa.
COLECTORES = {"blender_open_data", "caniuse_web3d", "pendiente"}
PREGUNTAS = {"P1", "P2", "P3", "P4", "P5", "P6", "P7"}

# Las siete familias de datos del plan maestro (docs/PLAN_MAESTRO.md, sección 2).
FAMILIAS = {
    "F1": "Telemetría de equipos",
    "F2": "Formas optimizadas (costo por operación)",
    "F3": "Texturas y materiales",
    "F4": "Herramientas",
    "F5": "Técnicas y conocimiento",
    "F6": "Aprendizaje",
    "F7": "Modelos 3D",
}

# A dónde va cada cosa. Todo entra primero crudo a Azure (bronce): así nada se pierde.
# Después, MongoDB guarda documentos y catálogos; Azure guarda telemetría y señales para el cubo.
DESTINOS = {
    "documentos": "MongoDB conocimiento_3d.documentos, después del embudo de calidad (procesar + publicar)",
    "catalogo": "MongoDB g7b_catalogo.<coleccion> (catalogar)",
    "telemetria": "Azure: bronce → cubo DuckDB del warehouse (g7b_almacen)",
    "senales": "Azure: oro/senales/ con el resumen semanal (senales) → cubo y panel",
}
REQUIERE_RESPETO = {"senales", "telemetria"}  # cifras: nunca texto completo ajeno


def familia(f):
    """Familia de datos de la fuente (F5 por omision)."""
    return f.get("familia", "F5")


def destino(f):
    """Destino de la fuente ('documentos' por omision)."""
    return f.get("destino", "documentos")


def validar(catalogo):
    """Devuelve la lista de errores; vacía si el catálogo es válido."""
    errores, ids = [], set()
    for i, f in enumerate(catalogo.get("fuentes", [])):
        nombre = f.get("id", f"#{i}")
        faltan = [c for c in OBLIGATORIOS if c not in f]
        if faltan:
            errores.append(f"{nombre}: faltan {', '.join(faltan)}")
            continue
        if f["id"] in ids:
            errores.append(f"{nombre}: id repetido")
        ids.add(f["id"])
        if f["modo"] not in MODOS:
            errores.append(f"{nombre}: modo desconocido {f['modo']!r}")
        if f["sensor"].get("tipo") not in SENSORES:
            errores.append(f"{nombre}: sensor desconocido {f['sensor'].get('tipo')!r}")
        if f["extractor"] not in EXTRACTORES:
            errores.append(f"{nombre}: extractor desconocido {f['extractor']!r}")
        if not set(f["preguntas"]) <= PREGUNTAS:
            errores.append(f"{nombre}: preguntas fuera del plan {sorted(set(f['preguntas']) - PREGUNTAS)}")
        if f["licencia_verificada"] and f["licencia"] == "por_confirmar":
            errores.append(f"{nombre}: licencia_verificada es true pero la licencia está por confirmar")
        if f["modo"] == "texto_completo" and f["licencia"] == "derechos_reservados":
            errores.append(f"{nombre}: con derechos reservados solo se permite solo_metadatos o agregados")
        if f["extractor"] == "zyte" and f["sensor"]["tipo"] in ("pagina", "sitemap") and "url" not in f["sensor"]:
            errores.append(f"{nombre}: el sensor necesita url")
        if familia(f) not in FAMILIAS:
            errores.append(f"{nombre}: familia desconocida {familia(f)!r}")
        if destino(f) not in DESTINOS:
            errores.append(f"{nombre}: destino desconocido {destino(f)!r}")
        if destino(f) == "catalogo" and not f.get("coleccion"):
            errores.append(f"{nombre}: un destino catalogo necesita coleccion")
        if destino(f) in REQUIERE_RESPETO and f["modo"] == "texto_completo":
            errores.append(f"{nombre}: telemetría y señales guardan cifras y metadatos, no texto_completo")
        if f["sensor"].get("tipo") == "sphinx" and not f["sensor"].get("versiones"):
            errores.append(f"{nombre}: el sensor sphinx necesita versiones")
        if f["sensor"].get("tipo") == "gitea_issues" and not f["sensor"].get("repo"):
            errores.append(f"{nombre}: el sensor gitea_issues necesita repo (dueño/nombre)")
        necesita = {"gitea_issues": "base", "discourse": "base", "github_releases": "repos", "json_api": "url", "sphinx": "base",
                    "atom": "url", "rss": "url"}.get(f["sensor"].get("tipo"))
        if necesita and necesita not in f["sensor"]:
            errores.append(f"{nombre}: el sensor {f['sensor']['tipo']} necesita {necesita}")
        # Separación de responsabilidades: las arañas de Zyte son para documentación; las cifras de
        # equipos y rendimiento las trae el radar de telemetría (o un sensor directo o un gestor externo).
        if f["extractor"] == "zyte" and destino(f) != "documentos":
            errores.append(f"{nombre}: las arañas de Zyte son solo para documentación (destino documentos)")
        if destino(f) == "telemetria" and f["extractor"] not in ("directo", "externo", "telemetria"):
            errores.append(f"{nombre}: la telemetría la trae el radar (extractor telemetria), un sensor directo "
                           "o un gestor externo")
        if f["extractor"] == "telemetria":
            if f.get("colector") not in COLECTORES:
                errores.append(f"{nombre}: el extractor telemetria necesita colector ({', '.join(sorted(COLECTORES))})")
            elif f.get("colector") == "pendiente" and f["activa"]:
                errores.append(f"{nombre}: no puede estar activa sin colector")
        if f["extractor"] == "externo" and not f.get("gestor"):
            errores.append(f"{nombre}: un extractor externo necesita gestor (quién lo trae)")
    return errores


def cargar(ruta=RUTA_CATALOGO):
    """Lee y valida el catalogo; ValueError con todos los errores si es invalido."""
    with open(ruta, encoding="utf-8") as archivo:
        catalogo = yaml.safe_load(archivo)
    errores = validar(catalogo)
    if errores:
        raise ValueError("Catálogo inválido:\n  " + "\n  ".join(errores))
    return catalogo


def vigilables(catalogo):
    """Lo que revisa «vigilar»: activa, con licencia confirmada y sin un gestor externo que la traiga.

    Las fuentes del radar de telemetría (extractor telemetria) tampoco: las trae «geodar telemetria».
    """
    return [f for f in catalogo["fuentes"]
            if f["activa"] and f["licencia_verificada"] and f["extractor"] not in ("externo", "telemetria")]


def de_telemetria(catalogo):
    """Lo que trae el radar de telemetría: activa, con licencia confirmada y con colector."""
    return [f for f in catalogo["fuentes"] if f["activa"] and f["licencia_verificada"]
            and f["extractor"] == "telemetria" and f.get("colector") != "pendiente"]


def por_destino(catalogo, nombre):
    """Fuentes con ese destino."""
    return [f for f in catalogo["fuentes"] if destino(f) == nombre]


def por_id(catalogo):
    """Mapa id -> fuente."""
    return {f["id"]: f for f in catalogo["fuentes"]}


def cargar_taxonomia(ruta=RUTA_TAXONOMIA):
    """Lee fuentes/taxonomia.yml."""
    with open(ruta, encoding="utf-8") as archivo:
        return yaml.safe_load(archivo)
