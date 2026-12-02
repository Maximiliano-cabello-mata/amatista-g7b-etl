# Verificación histórica del percentil

El archivo `percentiles.cpp` compara el P95 del prototipo con el valor de referencia en 64 trazas de 120 intervalos. El índice de referencia en un arreglo ordenado desde cero es 113. El caso de `control_negativo.cpp` afirma deliberadamente que una ventana vacía tiene P95 igual a uno. La verificación espera que la primera compilación tenga éxito y que la segunda falle en esa aserción.

```sh
c++ -std=c++17 -fsyntax-only percentiles.cpp
c++ -std=c++17 -fsyntax-only control_negativo.cpp
```
