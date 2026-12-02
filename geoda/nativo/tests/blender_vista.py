"""En una instancia de Blender de laboratorio, gira la vista y mide 121 dibujos."""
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


def iniciar():
    nucleo = Controlador(sys.argv[sys.argv.index("--") + 1])
    area = next(a for a in bpy.context.window.screen.areas if a.type == "VIEW_3D")
    vista = area.spaces.active.region_3d
    rotacion = vista.view_rotation.copy()
    marcas = []
    solicitado = 0
    inicio = time.monotonic()

    def dibujado():
        if bpy.context.area == area and len(marcas) < solicitado:
            marcas.append(Marca(time.perf_counter_ns() // 1000, 1, 1))

    manejador = bpy.types.SpaceView3D.draw_handler_add(dibujado, (), "WINDOW", "POST_PIXEL")

    def avanzar():
        nonlocal solicitado
        try:
            if time.monotonic() - inicio > 100:
                raise TimeoutError(f"Vista sin completar: {len(marcas)} marcas")
            if len(marcas) == 121:
                ventana, p95 = nucleo.medir(marcas)
                if ventana.cantidad != 120 or not p95:
                    raise RuntimeError("El núcleo no pudo medir el recorrido")
                bloques = [Bloque() for _ in range(3)]
                bloques[0].original = ventana
                bloques[0].comparable = 1
                decision = nucleo.evaluar(bloques, permitida=True)
                if decision != ("abstenerse", "datos_insuficientes", 1):
                    raise RuntimeError(f"Decisión inesperada para una sola fase: {decision}")
                bpy.types.SpaceView3D.draw_handler_remove(manejador, "WINDOW")
                vista.view_rotation = rotacion
                print("GEODA_VISTA " + json.dumps({"blender": bpy.app.version_string, "marcas": len(marcas),
                      "intervalos": ventana.cantidad, "p95_us": p95, "decision": decision}), flush=True)
                bpy.ops.wm.quit_blender()
                return None
            if solicitado == len(marcas):
                solicitado += 1
                giro = Quaternion((0, 0, 1), math.radians(solicitado * 0.5))
                vista.view_rotation = giro @ rotacion
                area.tag_redraw()
            return 0.003
        except Exception:
            traceback.print_exc()
            sys.stderr.flush()
            os._exit(1)  # Un fallo asíncrono también debe fallar el proceso de prueba.

    bpy.app.timers.register(avanzar, first_interval=0.1)


iniciar()
