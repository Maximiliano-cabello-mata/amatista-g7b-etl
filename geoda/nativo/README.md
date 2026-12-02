# Controlador de la vista 3D de Geoda

Biblioteca C++17 de laboratorio para evaluar un ajuste reversible de previsualización. El [planificador](../planificador.py) propone acciones para el equipo y la tarea. El controlador responde a una pregunta local: ¿una acción compatible mejora la fluidez de este recorrido y conserva el detalle que exige esta práctica?

## Compilar y probar

Desde la raíz del repositorio, con CMake 3.15 o posterior y un compilador C++17:

```sh
cmake -S geoda/nativo -B build/geoda -DCMAKE_BUILD_TYPE=Release
cmake --build build/geoda --config Release
cd build/geoda
ctest -C Release --output-on-failure
```

Para integrarla desde un proyecto CMake, añade `geoda/nativo` con `add_subdirectory` y enlaza el consumidor con `Geoda::controlador`. Es una biblioteca de cabeceras con memoria fija para los tiempos y funciona sin conexión.

### Prueba de la biblioteca dentro de Blender

El objetivo `geoda_vista` compila el controlador como biblioteca compartida. Su interfaz C está en `include/geoda/vista_v1.h`. El adaptador `blender/vista.py` lo carga con `ctypes` desde una ruta explícita. El cálculo del P95 y la decisión los ejecuta el mismo código C++17 que cubren las pruebas del controlador.

Desde la raíz, después de compilar, ejecuta `cmake --install build/geoda --config Release --prefix build/distribucion`. Abre una instancia de prueba con ventana:

```sh
blender --factory-startup --python-exit-code 2 --python geoda/nativo/tests/blender_vista.py -- build/distribucion/lib/libgeoda_vista.so
```

En Windows usa `build/distribucion/lib/geoda_vista.dll`. Esta instancia gira la vista de inicio medio grado por paso y termina por sí sola. La predicción de esta prueba es obtener 120 intervalos a partir de 121 dibujos de la misma órbita y una abstención por faltar el recorrido ajustado y el restaurado. El P95 incluye la cadencia del controlador de la prueba y de los eventos de Blender. Mide el intervalo entre dibujos observados por el callback. La presentación en el monitor y el rendimiento de un equipo N1 o N2 necesitan mediciones propias.

CTest ejecuta además los casos deterministas de la interfaz compilada con Python 3. Las entradas sintéticas permiten verificar los tres resultados y los motivos ante pérdida de detalle, una pausa nueva, restauración inválida o datos insuficientes. Las mediciones de un render final de Cycles pertenecen a otro tipo de ensayo y no proporcionan los intervalos de la vista.

## Del cuadro a la decisión

1. El adaptador comprueba la acción que propone Geoda, la versión de Blender y los requisitos de la práctica. Prepara una captura por vista. Entrega a `CapturaVista::registrar(marca_us, contexto, en_movimiento)` una marca monotónica en microsegundos por cuadro observado. La primera marca inicia la ventana. Cada una de las 120 siguientes aporta un intervalo.
2. `contexto` es un contador local que el adaptador cambia al iniciar una fase, cambiar de vista o editar la escena. Al detectar reposo, cambio de contexto o reloj inválido, la captura descarta el tramo incompleto. Al recibir `completa`, el adaptador copia `captura.ventana()` antes del siguiente reinicio. La ventana completa queda disponible mientras el contexto siga activo.
3. Un bloque compara el recorrido original (A), el ensayo con una propiedad cambiada (B) y el original restaurado (A′). El adaptador verifica la restauración y la comparabilidad. Si el alumno ya editó la propiedad, se respeta su valor y se invalida el bloque. Añade los conteos de las máscaras de referencia y ensayo, y el estado de los rasgos obligatorios. Las máscaras deben vivir hasta que retorne `evaluar`.
4. Con tres bloques, `geoda::evaluar(experimento)` devuelve decisión, motivo y bloque. Recomendar exige que pasen los tres. Descartar identifica una pérdida de calidad o un beneficio insuficiente. Abstenerse cubre datos insuficientes, incompatibilidad, una base inestable o un recorrido que ya es fluido. El adaptador es responsable de aplicar y restaurar las propiedades de Blender.

| Criterio inicial | Regla del laboratorio |
|---|---|
| Fluidez | P95 por rango más cercano, intervalo 114 de 120 en orden ascendente. El ensayo debe llegar a 33.333… ms o menos. |
| Necesidad | La más rápida de las dos referencias debe exceder el presupuesto de 30 FPS en más de 2 ms. |
| Repetibilidad | Las dos referencias pueden diferir hasta un 10 % sobre la más rápida. |
| Ganancia | El ajuste debe reducir al menos un 10 % el P95 respecto a la referencia más rápida. |
| Pausas | Se descarta una pausa nueva mayor que 100 ms si también supera los máximos de ambas referencias. |
| Calidad geométrica | Cada región de referencia debe tener píxeles y alcanzar un Dice de al menos 0.80. Los rasgos obligatorios de la práctica deben conservarse. |

Los umbrales son hipótesis para ensayos locales. Una práctica de iluminación requiere su propio indicador visual. El ensayo sintético de [captura](tests/captura.cpp) usa 40 ms → 32.4 ms → 40 ms, comprueba la decisión y después introduce una pausa de 180 ms en el último bloque. Los [casos de decisión](tests/controlador.cpp) cubren los límites y las abstenciones.

La [bitácora de ensayos en Blender](../laboratorio/2026-12-01/README.md) conserva las mediciones, los scripts, los binarios y las imágenes que respaldan estos resultados.

## Integración pendiente

La primera medición física requiere instrumentar el complemento de Blender con ventana, identificar qué evento corresponde al cuadro observado y medir el costo de captura. La [sonda de G7B](../../sonda/g7b_sonda.py) entrega hoy el promedio de un bloque de redibujados. Para calcular este P95 hacen falta los intervalos individuales. La recomendación queda local al experimento; la publicación de evidencia pasa por el flujo de G7B. [Diseño acordado](../../docs/GEODA_RESPONSABILIDADES.md).
