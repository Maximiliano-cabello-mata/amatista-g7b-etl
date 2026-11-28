# [REVISION 2026-11-27] Calibracion de la precision de candidatos documentales por fuente y modelo (limite inferior de Wilson 95 %).
# Entrada: algoritmos/documentacion/auditoria.json. Salida: {clave: {n, k, inferior95, habilitada}}.
"""Precisión de candidatos por fuente y versión del modelo, sobre páginas revisadas."""
import argparse
import json
from math import sqrt
from pathlib import Path
from urllib.parse import urldefrag

from motor_extraccion.documental import MODELO
from motor_extraccion.site import MODELO_SITE, MODELO_SITE_ANTERIOR

MODELOS = {MODELO, MODELO_SITE_ANTERIOR, MODELO_SITE}

AUDITORIA = Path(__file__).resolve().parents[1] / "algoritmos/documentacion/auditoria.json"
Z = 1.6448536269514722  # límite inferior unilateral del 95 %


# [REVISION-MUERTO] Otra copia de Wilson (tambien en amatista-ia y revisor): centralizar en un modulo comun.
def inferior(k, n):
    """Limite inferior unilateral de Wilson (z=1.645) de k exitos en n."""
    if not n:
        return 0.0
    p = k / n
    return (p + Z**2 / (2*n) - Z*sqrt(p*(1-p)/n + Z**2/(4*n*n))) / (1 + Z**2/n)


def clave(fuente, modelo):
    # Los índices guardados con v3 ya utilizan el identificador simple.
    """Clave de calibracion: la fuente sola (modelo v3) o 'modelo|fuente'."""
    return fuente if modelo == MODELO else f"{modelo}|{fuente}"


def calibraciones(filas):
    """Agrupa etiquetas por fuente/modelo (una por pagina) y calcula si se habilita (>= 0.80)."""
    grupos = {}
    for f in filas:
        if f["modelo"] not in MODELOS:
            continue
        if (type(f["util"]) is not bool or not f.get("revisor") or not f.get("id")
                or not str(f.get("url", "")).startswith(("https://", "http://"))):
            raise ValueError("Etiqueta incompleta de auditoría documental")
        pagina = urldefrag(f["url"])[0]
        grupo = grupos.setdefault(clave(f["fuente"], f["modelo"]), {})
        if pagina in grupo:
            raise ValueError("La muestra admite un candidato por página y fuente")
        grupo[pagina] = f["util"]
    return {fuente: {"n": len(g), "k": sum(g.values()), "inferior95": inferior(sum(g.values()), len(g)),
                     "habilitada": inferior(sum(g.values()), len(g)) >= 0.80}
            for fuente, g in grupos.items()}


def cargar(ruta=AUDITORIA):
    """Calibraciones desde el archivo de auditoria."""
    return calibraciones(json.loads(Path(ruta).read_text(encoding="utf-8")))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archivo", default=AUDITORIA)
    print(json.dumps(cargar(p.parse_args().archivo), ensure_ascii=False, indent=2))
