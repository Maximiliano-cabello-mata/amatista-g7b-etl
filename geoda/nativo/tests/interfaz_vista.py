"""Pruebas de la biblioteca compilada a través de la misma interfaz que usa Blender."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from vista import Bloque, Controlador, Marca, Region, Ventana


def recorrido(us):
    return [Marca(5_000_000_000 + i * us, 42, 1) for i in range(121)]


class InterfazVista(unittest.TestCase):
    def setUp(self):
        self.base, _ = nucleo.medir(recorrido(80_000))
        self.ajuste, _ = nucleo.medir(recorrido(32_000))
        self.regiones = (Region * 2)(Region(10, 0, 0), Region(8, 2, 2))
        self.bloques = [Bloque(self.base, self.ajuste, self.base, self.regiones, 2, 1, 1)
                        for _ in range(3)]

    def test_recorrido_y_percentil(self):
        muestra = recorrido(32_000)
        ventana, p95 = nucleo.medir(muestra)
        self.assertEqual((ventana.cantidad, p95), (120, 32_000))
        self.assertEqual(nucleo.medir(muestra[:-1])[1], 0)
        self.assertEqual(nucleo.medir(muestra + [muestra[-1]])[1], 0)

    def test_reloj_reposo_y_contexto(self):
        for campo, valor in (("us", 0), ("en_movimiento", 0), ("contexto", 41)):
            with self.subTest(campo=campo):
                muestra = recorrido(40_000)
                setattr(muestra[64], campo, valor)
                ventana, p95 = nucleo.medir(muestra)
                self.assertLess(ventana.cantidad, 120)
                self.assertEqual(p95, 0)

    def test_recomendar(self):
        self.assertEqual(nucleo.evaluar(self.bloques, permitida=True), ("recomendar", "cumple", 0))

    def test_perdida_visual_en_segunda_region(self):
        alteradas = (Region * 2)(Region(10, 0, 0), Region(2, 0, 8))
        self.bloques[2].regiones = alteradas
        self.assertEqual(nucleo.evaluar(self.bloques, permitida=True),
                         ("descartar", "calidad_insuficiente", 3))

    def test_restauracion_no_comparable(self):
        self.bloques[1].comparable = 0
        self.assertEqual(nucleo.evaluar(self.bloques, permitida=True),
                         ("abstenerse", "contexto_distinto", 2))

    def test_datos_ausentes(self):
        self.assertEqual(nucleo.evaluar([], permitida=True), ("abstenerse", "datos_insuficientes", 0))
        self.bloques[0].restaurada = Ventana()
        self.assertEqual(nucleo.evaluar(self.bloques, permitida=True),
                         ("abstenerse", "datos_insuficientes", 1))

    def test_sin_permiso(self):
        self.assertEqual(nucleo.evaluar(self.bloques, permitida=False), ("abstenerse", "sin_permiso", 0))

    def test_pausa_nueva(self):
        self.bloques[0].ensayo.intervalos[51] = 180_000
        self.assertEqual(nucleo.evaluar(self.bloques, permitida=True), ("descartar", "pausa_nueva", 1))


if __name__ == "__main__":
    nucleo = Controlador(sys.argv.pop(1))
    unittest.main(verbosity=2)
