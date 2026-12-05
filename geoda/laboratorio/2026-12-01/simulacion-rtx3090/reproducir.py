"""Reproduce el ranking y genera las comprobaciones del controlador en C++17.

Uso: python reproducir.py C:/TeoriaG7B/datos
Después: c++ -std=c++17 comprobar.cpp -o comprobar
"""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

SALIDA = Path(__file__).resolve().parent


def escribir_csv(nombre, filas):
    with (SALIDA / nombre).open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=filas[0].keys())
        escritor.writeheader()
        escritor.writerows(filas)


def con_mas_mediciones(filas):
    mayor = max(int(f["n"]) for f in filas)
    return sorted((f for f in filas if int(f["n"]) == mayor),
                  key=lambda f: (f["id"], f["version"], f["escena"]))


def evidencia(datos):
    ruta = datos / "combinaciones_medidas.csv"
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    modelo = json.loads((datos / "modelo.json").read_text(encoding="utf-8-sig"))
    total = sum(int(f["n"]) for f in filas)
    assert total == modelo["filas_usadas"] and len(filas) == modelo["combinaciones_medidas"]
    ganadores = con_mas_mediciones(filas)
    ids_ganadores = {f["id"] for f in ganadores}
    compatibles = [f for f in filas if tuple(map(int, f["version"].split("."))) >= (4, 2)]
    selecciones = {"maximo_por_combinacion": ganadores,
                   "misma_gpu_compatible": con_mas_mediciones([f for f in compatibles if f["id"] in ids_ganadores]),
                   "maximo_compatible": con_mas_mediciones(compatibles)}
    exportar = []
    for criterio, seleccion in selecciones.items():
        for f in seleccion:
            exportar.append({"criterio": criterio, **f})
    escribir_csv("render_observado.csv", exportar)
    gpu = Counter()
    for f in filas:
        gpu[f["id"]] += int(f["n"])
    return {"corte": "2026-11-22", "mediciones": total, "combinaciones": len(filas),
            "sha256_datos": hashlib.sha256(ruta.read_bytes()).hexdigest(),
            "dispositivo_backend_mas_medido_sumando_escenas_y_versiones": gpu.most_common(1)[0],
            "selecciones": selecciones}


def simulacion():
    verificaciones = [
        '#include "simulacion.hpp"',
        'using namespace simulacion;',
        'static_assert(sin_telemetria(false).motivo == Motivo::sin_permiso);',
        'static_assert(sin_telemetria(true).motivo == Motivo::datos_insuficientes);']
    filas = []
    umbrales = {}
    for base in (30000, 40000, 50000, 70000):
        aceptados = []
        for fraccion in range(101):
            ajuste = (base * (200 - fraccion) + 100) // 200 + 400
            if 30 * base <= 1060000:
                decision, motivo = "abstenerse", "sin_necesidad"
            elif 10 * (base - ajuste) < base:
                decision, motivo = "descartar", "mejora_insuficiente"
            elif 30 * ajuste > 1000000:
                decision, motivo = "descartar", "objetivo_incumplido"
            else:
                decision, motivo = "recomendar", "cumple"
                aceptados.append(fraccion)
            nombre = f"r_{base}_{fraccion}"
            verificaciones.extend([
                f"constexpr auto {nombre} = ejecutar({base}, {fraccion});",
                f"static_assert({nombre}.decision == Decision::{decision} && {nombre}.motivo == Motivo::{motivo});"])
            filas.append({"p95_base_ms": base / 1000, "fraccion_modificable_pct": fraccion,
                          "p95_adaptado_ms": ajuste / 1000, "reduccion_tiempo_pct": round(100 * (base-ajuste)/base, 3),
                          "decision": decision, "motivo": motivo})
        umbrales[base] = min(aceptados) if aceptados else None
    for variante, motivo in [("detalle_perdido", "calidad_insuficiente"),
                             ("tiron", "pausa_nueva"), ("deriva", "base_inestable")]:
        verificaciones.append(f"static_assert(ejecutar(40000, 40, Variante::{variante}).motivo == Motivo::{motivo});")
    verificaciones.append("int main() { return 0; }")
    (SALIDA / "comprobar.cpp").write_text("\n".join(verificaciones) + "\n", encoding="utf-8")
    escribir_csv("sensibilidad_vista.csv", filas)
    return {"escenarios_principales": len(filas), "minima_fraccion_entera_pct": umbrales,
            "controles_adicionales": 5}


if __name__ == "__main__":
    resumen = {"render": evidencia(Path(sys.argv[1])), "simulacion": simulacion()}
    (SALIDA / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(resumen["simulacion"]))
