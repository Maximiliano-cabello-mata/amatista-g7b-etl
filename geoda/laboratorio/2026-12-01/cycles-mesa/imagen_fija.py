"""Compara dos perfiles de muestreo contra una imagen de referencia independiente."""
import json
from pathlib import Path
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ensayo import ROOT, escena_mesa, leer_rgb, renderizar


def pixeles(archivo):
    return np.frombuffer(leer_rgb(archivo), dtype=np.uint8).reshape(160, 240, 3) / 255.0


def ssim_rgb(a, b):
    """SSIM medio RGB8, gaussiana 11x11, sigma 1.5 y covarianza poblacional."""
    pesos = np.exp(-np.arange(-5, 6) ** 2 / (2 * 1.5 ** 2))
    pesos /= pesos.sum()

    def media(x):
        def convolucion(v):
            return np.convolve(v, pesos, mode="valid")
        return np.apply_along_axis(convolucion, 0, np.apply_along_axis(convolucion, 1, x))

    ma, mb = media(a), media(b)
    va, vb = media(a * a) - ma**2, media(b * b) - mb**2
    cov = media(a * b) - ma * mb
    c1, c2 = 0.01**2, 0.03**2
    estructura = (2 * cov + c2) / (va + vb + c2)
    luminancia = (2 * ma * mb + c1) / (ma**2 + mb**2 + c1)
    return float((luminancia * estructura).mean())


regiones = {"global": (0, 0, 240, 160), "borde_tablero": (38, 32, 204, 89),
            "sombra_bajo_mesa": (72, 79, 149, 119)}


def calidad(referencia, imagen):
    return {nombre: ssim_rgb(referencia[y0:y1, x0:x1], imagen[y0:y1, x0:x1])
            for nombre, (x0, y0, x1, y1) in regiones.items()}


def caso(nombre, muestras, semilla, adaptativo):
    escena = escena_mesa()
    escena.render.use_persistent_data = False
    escena.cycles.samples = muestras
    escena.cycles.seed = semilla
    escena.cycles.adaptive_min_samples = 8
    escena.cycles.adaptive_threshold = 0.035
    escena.cycles.use_adaptive_sampling = adaptativo
    destino = ROOT / (nombre + ".png")
    inicio = time.perf_counter()
    renderizar(escena, 1, destino)
    duracion = time.perf_counter() - inicio
    return duracion, pixeles(destino)


tiempo_ref, referencia = caso("referencia512", 512, 197, False)
resultado = {
    "blender": bpy.app.version_string, "referencia_s": tiempo_ref,
    "regiones_xyxy": regiones, "muestras_max": 128, "muestras_min_adaptativo": 8,
    "umbral_ruido_adaptativo": 0.035, "umbral_ssim": 0.95,
    "perdida_max_ssim_respecto_fijo": 0.005, "ahorro_min_pct": 10,
    "victorias_min_de_4": 3, "pares": []
}
for indice, orden in enumerate(("AB", "BA", "AB", "BA"), 1):
    par = {"orden": orden}
    for modo in orden:
        duracion, imagen = caso(f"fija_{indice}{modo}", 128, 42, modo == "B")
        par[modo] = {"segundos": duracion, "ssim": calidad(referencia, imagen)}
    resultado["pares"].append(par)
    (ROOT / "fija.json").write_text(json.dumps(resultado, indent=2), encoding="utf-8")
    print("IMAGEN FIJA PAR", indice, flush=True)
