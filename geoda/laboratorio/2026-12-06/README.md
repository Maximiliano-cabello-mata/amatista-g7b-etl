# Geoda en Blender · bitácora hasta el 6 de diciembre de 2026

Geoda ya mide la vista de Blender, ensaya una malla de fondo más ligera y restaura la original. El ejecutable portátil de Windows usa un núcleo C++17 que se puede actualizar por separado. En el diorama probado en una laptop Ryzen 5 7520U, bajar un 75 % los triángulos del objeto de ensayo dejó prácticamente igual el tiempo por cuadro. En el ensayo independiente de Cycles, retirar un límite manual de hilos sí redujo el tiempo de render.

## Del modelo al ejecutable

| Etapa | Trabajo realizado y evidencia |
|---|---|
| Modelo de decisión | El planificador propone un ajuste. El núcleo decide recomendarlo, descartarlo o abstenerse según fluidez, repetibilidad y detalle visible. [Teoría y ecuaciones](../2026-12-01/teoria/TEORIA.md) |
| Simulación | Se seleccionó la RTX 3090 con OptiX a partir de mediciones agregadas de render y se simularon 404 condiciones de la vista. La ganancia de FPS en esa tarjeta sigue pendiente de medición física. [Datos y resultados](../2026-12-01/simulacion-rtx3090/RESULTADO.md) |
| Primeras pruebas con Cycles | En la mesa, el muestreo adaptativo aceleró el render pero perdió detalle en la sombra. Los datos persistentes conservaron los píxeles y ganaron en dos de cuatro pares. En el diorama a 720p, pasar de cuatro hilos manuales al modo automático de Blender redujo un **24,57 %** la mediana de tiempos ahorrados por par. Los 921 600 píxeles coincidieron en los cuatro pares. [Bitácora, escenas y mediciones](../2026-12-01/README.md) |
| Núcleo nativo y captura | Blender entrega marcas monotónicas al núcleo mediante una interfaz C y un adaptador Python. Una primera órbita de 121 marcas produjo 120 intervalos y una abstención al faltar los recorridos de comparación. [Primera integración](../2026-12-01/integracion/README.md) |
| Simplificación de fondo | A partir del uso de niveles de detalle en Godot, se probó la biblioteca C++ meshoptimizer v0.25. El adaptador instala un modificador temporal para la vista y retira los datos al terminar o interrumpirse la prueba. El piloto trabaja con geometría estática, deseleccionada y de sombreado uniforme. [Implementación del ensayo](../../nativo/blender/lod_temporal.py) · [CI](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/actions/runs/47258827294) |
| Ejecutable de Windows | El paquete contiene `Geoda.exe`, el motor `geoda_vista.dll` y el adaptador. Abre Blender en una instancia independiente y guarda los resultados en JSON y TXT. Las dos ejecuciones iniciales del portátil se recuperaron completas y se incluyen abajo. [Compilación inicial del ejecutable](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/actions/runs/47261572395) |
| Núcleo 1.1.0 | El mismo lanzador admite una DLL básica para medir una órbita o una DLL con simplificación para comparar tres bloques. El ejecutable y Blender consultan la versión y las funciones disponibles. Se comprobó la autoprueba en Windows con lanzador nuevo y DLL anterior, y con lanzador anterior y DLL nueva. Windows y Ubuntu compilaron y probaron ambas configuraciones. [Contrato de la ABI](../../nativo/include/geoda/nucleo_v1.h) · [CI de 1.1.0](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/actions/runs/47701505589) |

## Qué se midió en la vista

Cada bloque repite el mismo giro con la geometría original (A), con la copia (B) y tras restaurar el original (A′). Cada fase contiene 120 intervalos entre dibujos. El percentil 95 (P95) es el intervalo 114 de la serie ordenada de menor a mayor. La reducción del P95 se calcula como `100 × (1 − B / mínimo(A, A′))`. Un valor positivo indica que la copia acortó el tiempo de los cuadros lentos. La mediana se calcula sobre los porcentajes por bloque.

El controlador exige una mejora mínima del 10 % en los tres bloques, alcanzar el presupuesto de 33,33 ms y conservar los rasgos obligatorios de la práctica. También comprueba la necesidad del ajuste, la deriva de las referencias, las pausas nuevas y la coincidencia geométrica de cada región protegida. [Reglas y umbrales completos](../../nativo/README.md#del-cuadro-a-la-decisión)

### Laboratorio con pantalla virtual

En Blender 4.5.0 sobre Ubuntu, con rasterización por software, la esfera de fondo pasó de **81 920 a 20 480 triángulos**. El P95 con la copia fue de 45,710, 44,932 y 45,126 ms. La reducción frente a la referencia más rápida de cada bloque fue de **24,1 %, 23,6 % y 23,7 %**. Los tres resultados quedaron por encima de 33,33 ms. La deriva de las referencias superó el 10 % en el primer bloque. [Registro de las tres órbitas](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/actions/runs/47258827294)

### Laptop con Windows y diorama de Amatista

Se usó un Ryzen 5 7520U, ocho procesadores lógicos, 7,28 GiB de RAM utilizable y gráficos Radeon integrados. Blender 5.2.3 LTS dibujó con OpenGL en modo sólido en una vista de 785 × 535 píxeles. El equipo estaba en batería antes de las ejecuciones del portátil. La escena fue la reconstrucción de «Tu diorama en la galería». El ensayo añadió una esfera de 81 920 triángulos y redujo ese objeto a 20 480. La huella SHA-256 de la escena de entrada fue `91bc9f8ec526b3e9be15803fd92a497c7fa33cea9bb0da7b2f29927f1185fce5`. [Procedencia de la escena](../2026-12-01/cycles-diorama/LEEME.md)

| Ejecución | Bloque | Original (ms) | Copia (ms) | Restaurado (ms) | Reducción del P95 |
|---|---:|---:|---:|---:|---:|
| preliminar | 1 | 23,036 | 44,357 | 22,306 | -98,86 % |
| preliminar | 2 | 22,873 | 28,827 | 32,564 | -26,03 % |
| preliminar | 3 | 25,628 | 23,335 | 28,200 | 8,95 % |
| exe-1 | 1 | 13,118 | 12,379 | 13,522 | 5,63 % |
| exe-1 | 2 | 11,814 | 11,156 | 11,037 | -1,08 % |
| exe-1 | 3 | 12,081 | 11,562 | 10,926 | -5,82 % |
| exe-2 | 1 | 13,384 | 12,791 | 13,223 | 3,27 % |
| exe-2 | 2 | 10,857 | 10,817 | 11,948 | 0,37 % |
| exe-2 | 3 | 11,304 | 11,393 | 11,383 | -0,79 % |

La sesión preliminar arrancó directamente desde Blender y favoreció a la copia en uno de tres bloques. Las dos ejecuciones siguientes arrancaron desde `Geoda.exe`. En sus **seis bloques y 2 160 intervalos**, el P95 bajó tres veces y subió tres. La mediana de reducción fue **−0,21 %**. El mejor bloque llegó a +5,63 % y el peor a −5,82 %. El original ya estaba dentro del presupuesto de 30 FPS en los seis. Para esta escena y este equipo conviene conservar la geometría original. El motor devolvió `abstenerse / datos_insuficientes` al faltar las máscaras de calidad de la práctica. Estas mediciones corresponden al ejecutable anterior a 1.1.0; las pruebas posteriores de compatibilidad no cuantifican una mejora adicional.

El CSV conserva los P95 en microsegundos de las nueve comparaciones. Para esta publicación se recalculó cada P95 desde los intervalos del JSON local y se comprobó su igualdad con el valor emitido por C++. Las mediciones del laboratorio virtual corresponden a otra máquina y otra escena base. [Descargar los resultados agregados](vista-ryzen-7520u.csv)

### Comprobación del render final

En una prueba física independiente con Blender 5.2.3, la malla pasó de 20 480 a 5 120 triángulos en la vista y regresó a 20 480. Los renders de Cycles de 96 × 96 píxeles coincidieron antes del ensayo, durante el uso de la copia en la vista y tras restaurar la escena. La huella RGBA8 fue `41abfd41b7afb1be7af6b37f9f15229f1071767e1ae7b294c95998557d0b6468`. Al forzar deliberadamente la copia en el render cambió a `2cd914999ad4ac6555122b8208d0ac7d05e6904b13a5071da89ab9a12d2262dd`. Ese control permite detectar si el modificador afecta por error al render. El ahorro del 24,57 % en Cycles pertenece al experimento de cuatro hilos frente al modo automático. [Prueba de aislamiento](../../nativo/tests/blender_malla.py)

## Repetir la prueba y probar una actualización

Extraer el [paquete Windows x64 de 1.1.0](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/actions/runs/47701505589/artifacts/16009680927) completo. Si el artefacto de CI caduca, la [guía de compilación](../../nativo/README.md) permite reconstruirlo desde el repositorio. Desde la carpeta extraída se pueden ejecutar estas tres pruebas:

```powershell
.\Geoda.exe --autoprueba
.\Geoda.exe --escena "C:\Escenas\diorama.blend" --salida "C:\Ensayos\Geoda"
.\Geoda.exe --motor "C:\Geoda\candidato\geoda_vista.dll" --autoprueba
```

El primer comando verifica el motor instalado. El segundo abre la escena y guarda un informe local. El tercero comprueba una DLL candidata por separado. Omitir `--motor` en el siguiente arranque vuelve a usar la DLL del paquete. Los informes nuevos indican el modo, la versión del motor y la ABI. Una DLL v1 antigua compatible puede carecer de versión declarada. [Opciones del lanzador](../../nativo/windows/LEEME.txt)

## Trabajo pendiente

- Definir con una práctica real qué detalles deben seguir visibles al girar la vista. Medir sus regiones y rasgos obligatorios junto con los tiempos antes de recomendar un ajuste.
- Repetir el ensayo en equipos de aula identificados como N1 o N2, registrar el costo de la captura y comparar escenas donde la geometría sí limite la fluidez.
- Integrar la selección y restauración durante la edición en el complemento que reciben los alumnos. Las pruebas actuales usan instancias independientes de Blender y recorridos controlados.
