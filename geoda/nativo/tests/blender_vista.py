"""Mide dibujos de una órbita repetible en una instancia de Blender de laboratorio."""
import json
import math
import os
import sys
import time
import traceback
from pathlib import Path

import bpy
from mathutils import Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from vista import Bloque, Controlador, Marca


def recorridos(nucleo, con_malla):
    bloques = [Bloque() for _ in range(3)]
    tiempos = []
    if con_malla:
        from lod_temporal import ensayo_malla
        from malla import Simplificador
        simplificador = Simplificador(nucleo)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, calc_uvs=False, location=(3, 0, 0))
        objeto = bpy.context.object
        objeto.select_set(False)
        bpy.context.view_layer.objects.active = None

        def triangulos():
            bpy.context.view_layer.update()
            datos = objeto.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            datos.calc_loop_triangles()
            return len(datos.loop_triangles)

        total = triangulos()
        for bloque in bloques:
            bloque.original, a = yield
            with ensayo_malla(objeto, simplificador, objetivo=total // 4, error_maximo=0.01) as informe:
                assert triangulos() == informe["copia"] < total
                bloque.ensayo, b = yield
            assert triangulos() == total
            bloque.restaurada, restaurada = yield
            bloque.comparable = 1
            tiempos.append([a, b, restaurada])
    else:
        bloques[0].original, p95 = yield
        bloques[0].comparable = 1
    # El laboratorio registra tiempos. Aún falta la evidencia visual de la práctica.
    decision = nucleo.evaluar(bloques, permitida=True)
    if decision != ("abstenerse", "datos_insuficientes", 1):
        raise RuntimeError(f"Decisión inesperada sin máscaras de calidad: {decision}")
    resultado = {"blender": bpy.app.version_string, "marcas": 121, "intervalos": 120,
                 "decision": decision}
    if con_malla:
        resultado.update(informe, p95_us_por_bloque=tiempos)
    else:
        resultado["p95_us"] = p95
    print("GEODA_VISTA " + json.dumps(resultado), flush=True)


def iniciar():
    args = sys.argv[sys.argv.index("--") + 1:]
    nucleo = Controlador(args[0])
    area = next(a for a in bpy.context.window.screen.areas if a.type == "VIEW_3D")
    vista = area.spaces.active.region_3d
    rotacion = vista.view_rotation.copy()
    con_malla = "--malla" in args[1:]
    fases = recorridos(nucleo, con_malla)
    next(fases)
    # Cada fase comienza con los mismos dibujos de calentamiento fuera de la medición.
    previos = 8 if con_malla else 0
    marcas = []
    solicitado = 0
    contexto = 1
    inicio_fase = time.monotonic()

    def dibujado():
        if bpy.context.area == area and len(marcas) < solicitado:
            marcas.append(Marca(time.perf_counter_ns() // 1000, contexto, 1))

    manejador = bpy.types.SpaceView3D.draw_handler_add(dibujado, (), "WINDOW", "POST_PIXEL")

    def avanzar():
        nonlocal solicitado, contexto, inicio_fase
        try:
            if time.monotonic() - inicio_fase > 100:
                raise TimeoutError(f"Vista sin completar: {len(marcas)} marcas en fase {contexto}")
            if len(marcas) == 121 + previos:
                ventana, p95 = nucleo.medir(marcas[previos:])
                if ventana.cantidad != 120 or not p95:
                    raise RuntimeError("El núcleo no pudo medir el recorrido")
                try:
                    fases.send((ventana, p95))
                except StopIteration:
                    bpy.types.SpaceView3D.draw_handler_remove(manejador, "WINDOW")
                    vista.view_rotation = rotacion
                    bpy.ops.wm.quit_blender()
                    return None
                marcas.clear()
                solicitado = 0
                contexto += 1
                inicio_fase = time.monotonic()
            if solicitado == len(marcas):
                solicitado += 1
                giro = Quaternion((0, 0, 1), math.radians((solicitado - previos) * 0.5))
                vista.view_rotation = giro @ rotacion
                area.tag_redraw()
            return 0.003
        except Exception:
            traceback.print_exc()
            fases.close()
            sys.stderr.flush()
            os._exit(1)  # Un fallo asíncrono también debe fallar el proceso de prueba.

    bpy.app.timers.register(avanzar, first_interval=0.1)


iniciar()
