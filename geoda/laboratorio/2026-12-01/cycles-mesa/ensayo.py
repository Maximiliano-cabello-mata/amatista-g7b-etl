"""Ensayo local de datos persistentes en Cycles. Ejecutar con Blender en segundo plano."""
import hashlib
import json
from pathlib import Path
import struct
import time
import zlib

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent / "salida"
ROOT.mkdir(exist_ok=True)


def caja(nombre, centro, escala, material):
    bpy.ops.mesh.primitive_cube_add(size=2, location=centro)
    objeto = bpy.context.object
    objeto.name = nombre
    objeto.scale = escala
    objeto.data.materials.append(material)


def escena_mesa():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    escena = bpy.context.scene
    escena.render.engine = "CYCLES"
    escena.cycles.device = "CPU"
    escena.cycles.samples = 12
    escena.cycles.seed = 42
    escena.cycles.use_animated_seed = False
    escena.cycles.use_adaptive_sampling = False
    escena.cycles.use_denoising = False
    escena.render.threads_mode = "FIXED"
    escena.render.threads = 4
    escena.render.resolution_x = 240
    escena.render.resolution_y = 160
    escena.render.resolution_percentage = 100
    escena.render.image_settings.file_format = "PNG"
    escena.render.image_settings.color_mode = "RGB"
    escena.render.image_settings.color_depth = "8"
    escena.world = bpy.data.worlds.new("Mundo")
    escena.world.color = (0.15, 0.15, 0.15)
    madera = bpy.data.materials.new("Madera")
    madera.diffuse_color = (0.33, 0.12, 0.045, 1)
    suelo = bpy.data.materials.new("Suelo")
    suelo.diffuse_color = (0.45, 0.45, 0.45, 1)
    caja("Tablero", (0, 0, 1.15), (1.3, 0.65, 0.09), madera)
    for x in (-1.08, 1.08):
        for y in (-0.47, 0.47):
            caja("Pata", (x, y, 0.53), (0.09, 0.09, 0.53), madera)
    caja("Suelo", (0, 0, -0.06), (12, 12, 0.06), suelo)
    bpy.ops.object.light_add(type="AREA", location=(0.8, -2, 4))
    bpy.context.object.data.energy = 480
    bpy.context.object.data.shape = "DISK"
    bpy.context.object.data.size = 2
    bpy.ops.object.camera_add(location=(3.2, -4.5, 3))
    escena.camera = bpy.context.object
    return escena


def renderizar(escena, cuadro, archivo):
    escena.frame_set(cuadro)
    camara = escena.camera
    camara.location.x = 3.2 + 0.18 * (cuadro - 1)
    direccion = Vector((0, 0, 0.66)) - camara.location
    camara.rotation_euler = direccion.to_track_quat("-Z", "Y").to_euler()
    escena.render.filepath = str(archivo)
    bpy.ops.render.render(write_still=True)


def predictor_paeth(a, b, c):
    p = a + b - c
    distancias = (abs(p - a), abs(p - b), abs(p - c))
    return (a, b, c)[distancias.index(min(distancias))]


def leer_rgb(archivo):
    """Píxeles RGB8 reconstruidos, independientes de metadatos."""
    data = archivo.read_bytes()
    cursor = 8
    comprimido = bytearray()
    while cursor < len(data):
        n, = struct.unpack_from(">I", data, cursor)
        tipo = data[cursor + 4:cursor + 8]
        bloque = data[cursor + 8:cursor + 8 + n]
        if tipo == b"IHDR":
            cabecera = struct.unpack(">IIBBBBB", bloque)
            assert cabecera == (240, 160, 8, 2, 0, 0, 0)
        if tipo == b"IDAT":
            comprimido.extend(bloque)
        cursor += n + 12
    raw = zlib.decompress(comprimido)
    ancho = 3 * 240
    assert len(raw) == (ancho + 1) * 160
    pixeles = bytearray()
    anterior = bytearray(ancho)
    for inicio in range(0, len(raw), ancho + 1):
        filtro = raw[inicio]
        assert 0 <= filtro <= 4
        fila = bytearray(raw[inicio + 1:inicio + ancho + 1])
        for i in range(ancho):
            a = fila[i - 3] if i >= 3 else 0
            b = anterior[i]
            c = anterior[i - 3] if i >= 3 else 0
            pred = (0, a, b, (a + b) // 2, predictor_paeth(a, b, c))[filtro]
            fila[i] = (fila[i] + pred) % 256
        pixeles.extend(fila)
        anterior = fila
    return pixeles


def huella_rgb(archivo):
    return hashlib.sha256(leer_rgb(archivo)).hexdigest()


def secuencia(etiqueta, persistencia):
    escena = escena_mesa()
    escena.render.use_persistent_data = persistencia
    archivos, tiempos = [], []
    for cuadro in range(1, 5):
        archivo = ROOT / f"{etiqueta}_{cuadro}.png"
        inicio = time.perf_counter()
        renderizar(escena, cuadro, archivo)
        tiempos.append(time.perf_counter() - inicio)
        archivos.append(archivo)
    return {
        "persistencia": persistencia, "segundos_por_cuadro": tiempos,
        "segundos_totales": sum(tiempos), "sha256_rgb8": [huella_rgb(p) for p in archivos]
    }


if __name__ == "__main__":
    renderizar(escena_mesa(), 1, ROOT / "calentamiento.png")
    ensayo = {"blender": bpy.app.version_string, "pares": []}
    for indice, orden in enumerate(("AB", "BA", "AB", "BA"), 1):
        par = {"orden": orden}
        for modo in orden:
            par[modo] = secuencia(f"{indice}{modo}", modo == "B")
        ensayo["pares"].append(par)
        (ROOT / "mediciones.json").write_text(json.dumps(ensayo, indent=2), encoding="utf-8")
        print("PAR COMPLETO", indice, flush=True)
