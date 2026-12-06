"""Acceso local al controlador C++17 desde el Python de Blender."""
import ctypes as c
from pathlib import Path


class Marca(c.Structure):
    _fields_ = [("us", c.c_uint64), ("contexto", c.c_uint64), ("en_movimiento", c.c_uint32)]


class Ventana(c.Structure):
    _fields_ = [("intervalos", c.c_uint32 * 120), ("cantidad", c.c_uint32)]


class Region(c.Structure):
    _fields_ = [(nombre, c.c_uint32) for nombre in ("aciertos", "extras", "faltantes")]


class Bloque(c.Structure):
    _fields_ = [(nombre, Ventana) for nombre in ("original", "ensayo", "restaurada")] + [
        ("regiones", c.POINTER(Region)), ("cantidad_regiones", c.c_uint32),
        ("rasgos_intactos", c.c_uint32), ("comparable", c.c_uint32),
    ]


class Resultado(c.Structure):
    _fields_ = [("decision", c.c_char_p), ("motivo", c.c_char_p), ("bloque", c.c_uint32)]


def consultar_motor(lib):
    """Acepta el contrato v1 publicado y las bibliotecas v1 anteriores a la consulta."""
    vista = hasattr(lib, "geoda_medir_v1") and hasattr(lib, "geoda_evaluar_v1")
    malla = hasattr(lib, "geoda_simplificar_v1")
    consultar = getattr(lib, "geoda_consultar_motor_v1", None)
    if consultar is None:
        if not vista:
            raise ValueError("La biblioteca carece de la interfaz de vista v1 de Geoda")
        return None, malla
    consultar.argtypes = (c.c_uint32, c.POINTER(c.c_uint32))
    consultar.restype = c.c_char_p
    capacidades = c.c_uint32()
    version = consultar(1, c.byref(capacidades))
    if not version:
        raise ValueError("La biblioteca es incompatible con la ABI 1 de Geoda")
    if not (capacidades.value & 1 and vista) or (capacidades.value & 2 and not malla):
        raise ValueError("Las funciones de la biblioteca no coinciden con las capacidades de la ABI 1")
    return version.decode("ascii"), bool(capacidades.value & 2)


class Controlador:
    def __init__(self, biblioteca):
        self.lib = c.CDLL(str(Path(biblioteca).resolve(strict=True)))
        self.version, self.admite_malla = consultar_motor(self.lib)
        self.lib.geoda_medir_v1.argtypes = (c.POINTER(Marca), c.c_uint32, c.POINTER(Ventana))
        self.lib.geoda_medir_v1.restype = c.c_uint32
        self.lib.geoda_evaluar_v1.argtypes = (c.POINTER(Bloque), c.c_uint32, c.c_uint32)
        self.lib.geoda_evaluar_v1.restype = Resultado

    def medir(self, marcas):
        entrada = (Marca * len(marcas))(*marcas)
        ventana = Ventana()
        p95_us = self.lib.geoda_medir_v1(entrada, len(entrada), c.byref(ventana))
        return ventana, p95_us

    def evaluar(self, bloques, *, permitida):
        entrada = (Bloque * len(bloques))(*bloques)
        r = self.lib.geoda_evaluar_v1(entrada, len(entrada), permitida)
        return r.decision.decode("ascii"), r.motivo.decode("ascii"), r.bloque
