"""Comprueba la vista y el render en una escena de laboratorio creada en memoria."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from time import perf_counter

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from lod_temporal import ensayo_malla
from malla import Simplificador
from vista import Controlador


def contar_datos():
    return tuple(len(datos) for datos in (bpy.data.meshes, bpy.data.objects, bpy.data.node_groups))


def triangulos_en_vista(objeto):
    bpy.context.view_layer.update()
    malla = objeto.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    malla.calc_loop_triangles()
    return len(malla.loop_triangles)


def imagen(escena, ruta):
    escena.render.filepath = str(ruta)
    bpy.ops.render.render(write_still=True)
    datos = bpy.data.images.load(str(ruta), check_existing=False)
    try:
        datos.colorspace_settings.name = "Non-Color"
        pixeles = bytes(round(255 * v) for v in datos.pixels[:])
        # La esfera debe ocupar parte del encuadre sobre un fondo transparente.
        assert 0 in pixeles[3::4] and 255 in pixeles[3::4]
        return hashlib.sha256(pixeles).hexdigest()
    finally:
        bpy.data.images.remove(datos)


def probar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, calc_uvs=False)
    objeto = bpy.context.object
    objeto.select_set(False)
    bpy.context.view_layer.objects.active = None
    bpy.ops.object.camera_add(location=(0, -4, 1))
    escena = bpy.context.scene
    escena.camera = bpy.context.object
    escena.camera.rotation_euler = (Vector((0, 0, 0)) - escena.camera.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.light_add(type="POINT", location=(2, -3, 4))
    bpy.context.object.data.energy = 600
    escena.render.engine = "CYCLES"
    escena.cycles.device = "CPU"
    escena.cycles.samples = 2
    escena.cycles.use_denoising = False
    escena.cycles.seed = 42
    escena.render.resolution_x = escena.render.resolution_y = 96
    escena.render.resolution_percentage = 100
    escena.render.film_transparent = True
    escena.render.image_settings.color_mode = "RGBA"
    motor = Simplificador(Controlador(sys.argv[sys.argv.index("--") + 1]))
    total = triangulos_en_vista(objeto)
    original = objeto.data
    esperados = contar_datos()
    with tempfile.TemporaryDirectory() as temporal:
        carpeta = Path(temporal)
        antes = imagen(escena, carpeta / "original.png")
        inicio = perf_counter()
        with ensayo_malla(objeto, motor, objetivo=total // 4, error_maximo=0.01) as informe:
            assert 0 < triangulos_en_vista(objeto) == informe["copia"] < total
            informe["preparacion_ms"] = round((perf_counter() - inicio) * 1000, 2)
            assert objeto.data == original
            durante = imagen(escena, carpeta / "durante.png")
            # Control de sensibilidad: forzar la copia en Cycles solo en esta escena de prueba.
            objeto.modifiers[-1].show_render = True
            copia_forzada = imagen(escena, carpeta / "control.png")
            assert copia_forzada != antes, "El render debe poder distinguir ambas mallas"
        assert triangulos_en_vista(objeto) == total and antes == durante
        despues = imagen(escena, carpeta / "restaurada.png")
        assert antes == despues and contar_datos() == esperados
    try:
        with ensayo_malla(objeto, motor, objetivo=total // 4, error_maximo=0.01):
            raise InterruptedError("Interrupción simulada")
    except InterruptedError:
        pass
    assert not objeto.modifiers and contar_datos() == esperados
    objeto.select_set(True)
    try:
        with ensayo_malla(objeto, motor, objetivo=total // 4, error_maximo=0.01):
            raise AssertionError("Se alteró la malla seleccionada")
    except ValueError:
        pass
    assert triangulos_en_vista(objeto) == total and contar_datos() == esperados
    print("GEODA_MALLA " + json.dumps({**informe, "blender": bpy.app.version_string,
          "triangulos_restaurados": total, "sha256_rgba8": antes, "sha256_control": copia_forzada}), flush=True)


probar()
