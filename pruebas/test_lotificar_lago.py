"""Pruebas unitarias de herramientas.lotificar_lago."""
from g7b_lago.memoria import LagoMemoria
from herramientas.lotificar_lago import (
    exportar_bronce_limpio,
    extraer_texto_bronce,
    lotificar_y_muestrear,
    render_markdown,
)


def test_lotificar_y_muestrear_agrupa_y_extrae_muestras():
    lago = LagoMemoria()
    docs = [
        {
            "fuente": "blender-api-python",
            "url": f"https://docs.blender.org/api/5.3/mod_{i:03d}.html",
            "titulo": f"Módulo {i}",
            "texto": f"Documentación técnica del módulo {i} de Blender 5.3 con parámetros y ejemplos.",
            "origen": "bronce/zyte/paginas/2026-12-03/883618-3-13.jsonl.gz",
            "metadatos": {"modelo_documental": "site/4.1", "citas": []},
            "embudo": {"estado": "revision", "etapa": "documental", "motivos": ["consultar evidencia en bronce"]},
        }
        for i in range(15)
    ]
    lago.subir_jsonl_gz("plata/revision/zyte/paginas/2026-12-03/883618-3-13.jsonl.gz", docs)

    rep = lotificar_y_muestrear(lago, prefijo="plata/", filtro_fecha="2026-12-03", muestras_por_lote=4, tamano_lote=10)

    assert rep["archivos_leidos"] == 1
    assert rep["total_registros"] == 15
    assert len(rep["lotes_por_fuente"]) == 1
    assert len(rep["lotes_por_fuente"][0]["muestras"]) == 4
    assert len(rep["lotes_operativos"]) == 2
    assert rep["lotes_operativos"][0]["lote_id"] == "LOTE_001"
    assert rep["lotes_operativos"][0]["cantidad"] == 10
    assert rep["lotes_operativos"][1]["cantidad"] == 5

    md = render_markdown(rep)
    assert "blender-api-python" in md
    assert "LOTE_001" in md


def test_extraer_texto_bronce_desde_bloques_y_exportar(tmp_path):
    lago = LagoMemoria()
    reg_api = {
        "fuente": "blender-api-python",
        "url": "https://docs.blender.org/api/5.3/bmesh.html",
        "titulo": "BMesh Module (bmesh)",
        "fragmentos": [
            {
                "titulo": "Intro",
                "bloques": [
                    {"texto": "This module provides access to blenders bmesh data structures."},
                    {"texto": "import bmesh; bm = bmesh.new()"},
                ],
            }
        ],
    }
    assert "bmesh.new()" in extraer_texto_bronce(reg_api)
    lago.subir_jsonl_gz("bronce/zyte/paginas/2026-12-03/883618-3-13.jsonl.gz", [reg_api])
    gz_out = tmp_path / "bronce.jsonl.gz"
    res = exportar_bronce_limpio(lago, prefijo="bronce/", filtro_fecha="2026-12-03", salida_gz=gz_out)
    assert res["total_registros"] == 1
    assert gz_out.exists()

