"""Lotifica documentos del lago (plata/) por fuente/estado y extrae muestras representativas por lote."""
import argparse
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from g7b_lago.lago import Lago


def _resumir_doc(doc, max_chars=360):
    texto = " ".join(str(doc.get("texto") or "").split())
    meta = doc.get("metadatos") or {}
    embudo = doc.get("embudo") or {}
    citas = meta.get("citas") or []
    return {
        "fuente": doc.get("fuente") or "desconocida",
        "url": doc.get("url") or "",
        "titulo": str(doc.get("titulo") or "")[:160],
        "origen": doc.get("origen") or "",
        "estado": embudo.get("estado") or "desconocido",
        "etapa": embudo.get("etapa") or "",
        "motivos": embudo.get("motivos") or [],
        "modelo_documental": meta.get("modelo_documental") or "",
        "citas_n": len(citas) if isinstance(citas, list) else 0,
        "palabras": len(texto.split()) if texto else 0,
        "extracto": texto[:max_chars] + ("…" if len(texto) > max_chars else ""),
    }


def _muestrear_equidistante(items, k):
    """Toma k muestras repartidas uniformemente sobre la lista ordenada por URL."""
    if len(items) <= k:
        return list(items)
    paso = (len(items) - 1) / (k - 1) if k > 1 else 1
    indices = sorted({round(i * paso) for i in range(k)})
    return [items[i] for i in indices]


def lotificar_y_muestrear(lago, prefijo="plata/", filtro_fecha="", muestras_por_lote=6, tamano_lote=200):
    """Recorre blobs en `prefijo`, agrupa por fuente y estado, lotifica y extrae muestras."""
    rutas = sorted(r for r in lago.listar(prefijo) if r.endswith(".jsonl.gz"))
    if filtro_fecha:
        rutas = [r for r in rutas if f"/{filtro_fecha}/" in r]

    por_fuente = defaultdict(list)
    por_archivo = {}
    totales_estado = Counter()
    totales_motivo = Counter()

    for ruta in rutas:
        docs = lago.leer_jsonl_gz(ruta)
        est_archivo = Counter()
        fuentes_archivo = Counter()
        for doc in docs:
            resumen = _resumir_doc(doc)
            por_fuente[resumen["fuente"]].append(resumen)
            est_archivo[resumen["estado"]] += 1
            fuentes_archivo[resumen["fuente"]] += 1
            totales_estado[resumen["estado"]] += 1
            for m in (resumen["motivos"] or ["sin motivo"]):
                totales_motivo[f"{resumen['estado']}:{resumen['etapa']}:{m}"] += 1
        por_archivo[ruta] = {
            "registros": len(docs),
            "estados": dict(est_archivo),
            "fuentes": dict(fuentes_archivo),
        }

    lotes_fuente = []
    indice_lotes = []
    lote_num = 1
    for fuente in sorted(por_fuente):
        docs_f = sorted(por_fuente[fuente], key=lambda d: (d["estado"], d["url"]))
        estados_f = Counter(d["estado"] for d in docs_f)
        motivos_f = Counter(
            f"{d['estado']}:{d['etapa']}:{(d['motivos'] or ['sin motivo'])[0]}"
            for d in docs_f
        )
        palabras_lista = [d["palabras"] for d in docs_f if d["palabras"] > 0]
        mediana_pal = sorted(palabras_lista)[len(palabras_lista) // 2] if palabras_lista else 0

        # Muestras estratificadas: priorizar variedad de estados y URLs equidistantes
        muestras = []
        estados_presentes = [e for e in ("aceptado", "revision", "rechazado") if estados_f[e] > 0]
        cuota = max(1, muestras_por_lote // max(1, len(estados_presentes)))
        for est in estados_presentes:
            sub = [d for d in docs_f if d["estado"] == est]
            muestras.extend(_muestrear_equidistante(sub, cuota))
        if len(muestras) < muestras_por_lote:
            faltan = muestras_por_lote - len(muestras)
            usadas = {m["url"] for m in muestras}
            resto = [d for d in docs_f if d["url"] not in usadas]
            muestras.extend(_muestrear_equidistante(resto, faltan))

        lotes_fuente.append({
            "fuente": fuente,
            "total_docs": len(docs_f),
            "estados": dict(estados_f),
            "mediana_palabras": mediana_pal,
            "top_motivos": motivos_f.most_common(5),
            "muestras": muestras[:muestras_por_lote],
        })

        # Sub-lotes operativos de tamaño fijo para auditoría/destilación
        for inicio in range(0, len(docs_f), tamano_lote):
            bloque = docs_f[inicio:inicio + tamano_lote]
            indice_lotes.append({
                "lote_id": f"LOTE_{lote_num:03d}",
                "fuente": fuente,
                "cantidad": len(bloque),
                "estados": dict(Counter(d["estado"] for d in bloque)),
                "url_inicio": bloque[0]["url"],
                "url_fin": bloque[-1]["url"],
                "muestra_cabecera": bloque[0],
            })
            lote_num += 1

    return {
        "generado_en": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "prefijo": prefijo,
        "filtro_fecha": filtro_fecha or "todas",
        "archivos_leidos": len(rutas),
        "total_registros": sum(totales_estado.values()),
        "totales_estado": dict(totales_estado),
        "top_motivos": totales_motivo.most_common(12),
        "archivos": por_archivo,
        "lotes_por_fuente": lotes_fuente,
        "lotes_operativos": indice_lotes,
    }


def render_markdown(reporte):
    """Genera un informe Markdown legible con la lotificación y muestras por fuente."""
    lineas = [
        "# Lotificación y Muestras del Lago G7B",
        "",
        f"- **Generado:** `{reporte['generado_en']}`",
        f"- **Prefijo:** `{reporte['prefijo']}` · **Fecha:** `{reporte['filtro_fecha']}`",
        f"- **Archivos leídos:** `{reporte['archivos_leidos']}` · **Registros totales:** `{reporte['total_registros']}`",
        f"- **Estados:** `{json.dumps(reporte['totales_estado'], ensure_ascii=False)}`",
        f"- **Lotes operativos generados:** `{len(reporte['lotes_operativos'])}`",
        "",
        "## Resumen por fuente",
        "",
        "| Fuente | Docs | Aceptado | Revisión | Rechazado | Mediana palabras | Motivo principal |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for lf in reporte["lotes_por_fuente"]:
        est = lf["estados"]
        top_m = lf["top_motivos"][0][0] if lf["top_motivos"] else "-"
        lineas.append(
            f"| `{lf['fuente']}` | {lf['total_docs']} | {est.get('aceptado', 0)} | "
            f"{est.get('revision', 0)} | {est.get('rechazado', 0)} | {lf['mediana_palabras']} | `{top_m}` |"
        )

    lineas.extend(["", "## Índice de lotes operativos", "", "| Lote | Fuente | Docs | Estados | URL inicio |", "|---|---|---:|---|---|"])
    for lo in reporte["lotes_operativos"]:
        lineas.append(
            f"| `{lo['lote_id']}` | `{lo['fuente']}` | {lo['cantidad']} | "
            f"`{json.dumps(lo['estados'], ensure_ascii=False)}` | {lo['url_inicio']} |"
        )

    lineas.extend(["", "## Muestras reales por fuente"])
    for lf in reporte["lotes_por_fuente"]:
        lineas.extend(["", f"### `{lf['fuente']}` ({lf['total_docs']} docs)", ""])
        for idx, m in enumerate(lf["muestras"], 1):
            motivos = ", ".join(m["motivos"]) if m["motivos"] else "ninguno"
            lineas.append(
                f"{idx}. **[{m['estado']}/{m['etapa']}]** `{m['titulo'] or '(sin título)'}` — "
                f"{m['palabras']} pal., {m['citas_n']} citas · {m['url']}  \n"
                f"   *Motivo:* `{motivos}`  \n"
                f"   *Extracto:* {m['extracto'] or '(vacío)'}"
            )
    return "\n".join(lineas) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prefijo", default="plata/", help="Prefijo del lago a inspeccionar (default: plata/)")
    p.add_argument("--fecha", default="", help="Filtrar por subcarpeta YYYY-MM-DD (vacío = todas)")
    p.add_argument("--muestras", type=int, default=6, help="Muestras por fuente")
    p.add_argument("--tamano-lote", type=int, default=200, help="Tamaño de cada lote operativo")
    p.add_argument("--salida-dir", default="salidas_lotes", help="Directorio de salida")
    args = p.parse_args(argv)

    lago = Lago.desde_entorno()
    reporte = lotificar_y_muestrear(
        lago,
        prefijo=args.prefijo,
        filtro_fecha=args.fecha,
        muestras_por_lote=args.muestras,
        tamano_lote=args.tamano_lote,
    )
    out = Path(args.salida_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "muestras_lotes_lago.json").write_text(json.dumps(reporte, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "muestras_lotes_lago.md").write_text(render_markdown(reporte), encoding="utf-8")
    print(json.dumps({
        "archivos_leidos": reporte["archivos_leidos"],
        "total_registros": reporte["total_registros"],
        "fuentes": len(reporte["lotes_por_fuente"]),
        "lotes_operativos": len(reporte["lotes_operativos"]),
        "totales_estado": reporte["totales_estado"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
