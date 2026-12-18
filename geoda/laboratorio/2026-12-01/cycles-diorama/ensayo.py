"""Render de un diorama de Amatista. Ejecutar con Blender en segundo plano."""
import datetime as dt
import hashlib
import json
import math
import os
import platform
import statistics
import time
from pathlib import Path

import bpy
import numpy as np
import OpenImageIO as oiio
from mathutils import Vector


ROOT = Path(__file__).resolve().parent
SOURCE = json.loads((ROOT / "referencia.json").read_text(encoding="utf-8-sig"))
OUT = ROOT / "salida" / dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
OUT.mkdir(parents=True)
ORDERS = ["AB", "BA", "BA", "AB"]


def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def linear(channel):
    value = int(channel, 16) / 255
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def build_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = SOURCE["title"]
    ref = SOURCE["reference"]
    for item in ref["parts"]:
        primitive = item["primitive"]
        position = item.get("location", (0, 0, 0))
        if primitive == "cube":
            bpy.ops.mesh.primitive_cube_add(size=1, location=position)
        elif primitive == "cone":
            bpy.ops.mesh.primitive_cone_add(vertices=item["segments"], radius1=0.5, depth=1, location=position)
        elif primitive == "cylinder":
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.5, depth=1, location=position)
        elif primitive == "plane":
            bpy.ops.mesh.primitive_plane_add(size=1, location=position)
        else:
            raise ValueError(primitive)
        obj = bpy.context.object
        obj.name = item.get("name", "Suelo")
        obj.scale = tuple(v if v else 1 for v in item["size"])
        obj.rotation_euler = tuple(math.radians(x) for x in item.get("rotation", (0, 0, 0)))
        color = item["color"].lstrip("#")
        rgb = tuple(linear(color[i:i + 2]) for i in (0, 2, 4))
        mat = bpy.data.materials.new(obj.name)
        mat.use_nodes = True
        mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*rgb, 1)
        mat.diffuse_color = (*rgb, 1)
        obj.data.materials.append(mat)
    target = ref["camera"]["target"]
    for item in ref["lights"]:
        bpy.ops.object.light_add(type=item["type"], location=item["location"])
        obj = bpy.context.object
        obj.name = item["name"]
        obj.data.energy = item["energy"]
        point_at(obj, target)
    bpy.ops.object.camera_add(location=ref["camera"]["location"])
    scene.camera = bpy.context.object
    point_at(scene.camera, target)
    scene.camera.data.lens = 32
    scene.world = bpy.data.worlds.new("Ambiente")
    scene.world.color = (0.12, 0.12, 0.12)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.seed = 42
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_use_gpu = False
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.threads_mode = "AUTO"
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "diorama.blend"))
    return scene


def read_rgb(path):
    image = oiio.ImageInput.open(str(path))
    if image is None:
        raise OSError(path)
    try:
        spec = image.spec()
        if (spec.width, spec.height, spec.nchannels) != (1280, 720, 3) or str(spec.format) != "uint8":
            raise ValueError("Formato de PNG inesperado")
        return np.ascontiguousarray(image.read_image(oiio.UINT8))
    finally:
        image.close()


def render(scene, mode, label):
    if mode == "A":
        scene.render.threads_mode = "FIXED"
        scene.render.threads = 4
    else:
        scene.render.threads_mode = "AUTO"
    dest = OUT / (label + ".png")
    scene.render.filepath = str(dest)
    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    seconds = time.perf_counter() - start
    pixels = read_rgb(dest)
    if pixels.max() == pixels.min():
        raise ValueError("La imagen tiene un único color")
    return {
        "archivo": dest.name, "segundos": seconds, "modo_hilos": scene.render.threads_mode,
        "hilos_informados_blender": scene.render.threads,
        "sha256_rgb8": hashlib.sha256(pixels.tobytes()).hexdigest(),
    }, pixels


def processor_name():
    if os.name == "nt":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    return platform.processor() or platform.machine()


def run():
    scene = build_scene()
    data = {
        "practica": SOURCE["id"], "version_practica": SOURCE["version"],
        "blender": bpy.app.version_string, "build": bpy.app.build_hash.decode(),
        "cpu": processor_name(), "procesadores_logicos_SO": os.cpu_count(),
        "sistema": platform.platform(), "motor": scene.render.engine, "dispositivo": scene.cycles.device,
        "resolucion": [1280, 720], "muestras": scene.cycles.samples, "semilla": scene.cycles.seed,
        "denoiser": scene.cycles.denoiser, "transformacion_color": scene.view_settings.view_transform,
        "ordenes": ORDERS, "regla": {"ahorro_mediano_min_pct": 10, "victorias_min": 3,
                                      "pixeles_distintos_max_por_par": 0},
        "calentamiento": {}, "pares": [],
    }
    for mode in "AB":
        data["calentamiento"][mode], _ = render(scene, mode, "previo_" + mode)
    for index, order in enumerate(ORDERS, 1):
        pair = {"orden": order}
        images = {}
        for mode in order:
            pair[mode], images[mode] = render(scene, mode, f"par{index}_{mode}")
        delta = np.abs(images["A"].astype(np.int16) - images["B"].astype(np.int16))
        pair["pixeles_distintos"] = int(np.any(delta != 0, axis=-1).sum())
        pair["diferencia_max_canal"] = int(delta.max())
        pair["ahorro_pct"] = 100 * (1 - pair["B"]["segundos"] / pair["A"]["segundos"])
        data["pares"].append(pair)
        (OUT / "mediciones.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Par {index}: {pair['ahorro_pct']:.1f}% | {pair['pixeles_distintos']} píxeles", flush=True)
    pairs = data["pares"]
    gain = statistics.median(p["ahorro_pct"] for p in pairs)
    wins = sum(p["ahorro_pct"] > 0 for p in pairs)
    equal = sum(p["pixeles_distintos"] == 0 for p in pairs)
    data["resumen"] = {
        "mediana_4_s": statistics.median(p["A"]["segundos"] for p in pairs),
        "mediana_auto_s": statistics.median(p["B"]["segundos"] for p in pairs),
        "ahorro_mediano_emparejado_pct": gain, "victorias_auto": wins, "pares_identicos": equal,
        "cumple_regla": gain >= 10 and wins >= 3 and equal == len(pairs),
    }
    (OUT / "mediciones.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(data["resumen"]), flush=True)


if __name__ == "__main__":
    run()
