"""Pruebas del ABI opcional con la biblioteca compilada."""
from array import array
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from malla import Simplificador
from vista import Controlador

motor = Simplificador(Controlador(sys.argv.pop()))


class Malla(unittest.TestCase):
    def setUp(self):
        self.xyz = array("f", [v for y in range(5) for x in range(5) for v in (x, y, 0)])
        self.indices = array("I")
        for y in range(4):
            for x in range(4):
                a = 5 * y + x
                self.indices.extend((a, a + 1, a + 5, a + 5, a + 1, a + 6))

    def test_compacta_y_respeta_el_borde(self):
        original = self.xyz[:], self.indices[:]
        xyz, caras, error = motor.reducir(self.xyz, self.indices, 20, 0.01)
        self.assertLess(len(caras), len(self.indices))
        self.assertLessEqual(error, 0.01)
        self.assertEqual(set(caras), set(range(len(xyz) // 3)))
        puntos = set(zip(xyz[::3], xyz[1::3], xyz[2::3]))
        for x in range(5):
            for y in range(5):
                if x in (0, 4) or y in (0, 4):
                    self.assertIn((x, y, 0), puntos)
        self.assertEqual((self.xyz, self.indices), original)

    def test_tolerancia_impide_reducir(self):
        xyz = array("f", [0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0])
        self.assertIsNone(motor.reducir(xyz, array("I", [0, 1, 2, 0, 2, 3]), 1, 0))

    def test_entradas_invalidas(self):
        for valor in (-0.1, float("nan"), 1.1):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                motor.reducir(self.xyz, self.indices, 20, valor)
        self.indices[0] = 999
        with self.assertRaises(ValueError):
            motor.reducir(self.xyz, self.indices, 20, 0.1)
        self.indices[0] = 0
        self.xyz[0] = float("inf")
        with self.assertRaises(ValueError):
            motor.reducir(self.xyz, self.indices, 20, 0.1)


if __name__ == "__main__":
    unittest.main()
