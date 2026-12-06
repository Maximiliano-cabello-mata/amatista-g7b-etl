"""Interfaz del ensayo opcional de mallas. Solo intercambia posiciones e índices."""
import ctypes as c
from array import array


class ResultadoMalla(c.Structure):
    _fields_ = [("vertices", c.c_uint32), ("triangulos", c.c_uint32), ("error", c.c_float)]


class Simplificador:
    def __init__(self, controlador):
        if not controlador.admite_malla:
            raise ValueError("Este motor admite la vista, pero carece del simplificador de mallas v1")
        self.funcion = controlador.lib.geoda_simplificar_v1
        self.funcion.argtypes = [
            c.POINTER(c.c_float), c.c_uint32, c.POINTER(c.c_uint32), c.c_uint32,
            c.c_uint32, c.c_float, c.POINTER(c.c_float), c.POINTER(c.c_uint32),
            c.POINTER(ResultadoMalla),
        ]
        self.funcion.restype = c.c_int

    def reducir(self, xyz, indices, objetivo, error_maximo):
        if xyz.typecode != "f" or indices.typecode != "I" or xyz.itemsize != 4 or indices.itemsize != 4:
            raise TypeError("Se requieren coordenadas float32 e índices uint32")
        if len(xyz) % 3 or len(indices) % 3:
            raise ValueError("Se requieren ternas de coordenadas e índices")
        vertices, triangulos = len(xyz) // 3, len(indices) // 3
        if not (3 <= vertices <= 1_000_000 and 1 <= objetivo < triangulos <= 1_000_000):
            raise ValueError("Cantidad de vértices, triángulos u objetivo fuera del piloto")
        coordenadas = c.c_float * len(xyz)
        caras = c.c_uint32 * len(indices)
        salida_xyz = array("f", [0]) * len(xyz)
        salida_indices = array("I", [0]) * len(indices)
        r = ResultadoMalla()
        estado = self.funcion(coordenadas.from_buffer(xyz), vertices, caras.from_buffer(indices),
                              triangulos, objetivo, error_maximo, coordenadas.from_buffer(salida_xyz),
                              caras.from_buffer(salida_indices), c.byref(r))
        if estado == 0:
            return None
        if estado == -2:
            raise MemoryError("Memoria insuficiente para la simplificación")
        if estado != 1:
            raise ValueError("La malla o el límite de error son inválidos")
        del salida_xyz[3 * r.vertices:]
        del salida_indices[3 * r.triangulos:]
        return salida_xyz, salida_indices, r.error
