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

## Ensayo de una malla de fondo

La biblioteca puede incluir el simplificador C++ de [meshoptimizer v0.25](https://github.com/zeux/meshoptimizer/tree/6daea4695c48338363b08022d2fb15deaef6ac09).
Desde la raíz, prepara las fuentes una vez. La compilación usa esa copia local. La configuración básica del controlador sigue funcionando sin ella.

```sh
git clone --branch v0.25 --depth 1 https://github.com/zeux/meshoptimizer.git build/fuentes-meshopt
cmake -S geoda/nativo -B build/geoda-lod -DCMAKE_BUILD_TYPE=Release -DGEODA_MESHOPT_SOURCE_DIR=build/fuentes-meshopt
cmake --build build/geoda-lod --config Release
ctest --test-dir build/geoda-lod -C Release --output-on-failure
cmake --install build/geoda-lod --config Release --prefix build/lod
blender -b --factory-startup --python-exit-code 2 --python geoda/nativo/tests/blender_malla.py -- build/lod/lib/libgeoda_vista.so
blender --factory-startup --python-exit-code 2 --python geoda/nativo/tests/blender_vista.py -- build/lod/lib/libgeoda_vista.so --malla
```

En Windows usa `build/lod/lib/geoda_vista.dll`. Se instala el aviso MIT de meshoptimizer junto a la biblioteca. El comando con ventana debe ejecutarse en una **instancia de laboratorio nueva**. El ensayo crea su propia geometría y cierra Blender al acabar.

- **Núcleo.** `geoda_simplificar_v1` recibe XYZ, índices, objetivo de triángulos y tolerancia de error geométrico relativo. Conserva los vértices de borde, compacta las posiciones utilizadas y devuelve los recuentos reales. La tolerancia puede impedir llegar al objetivo. La calidad visual se evalúa por separado.
- **Blender.** `ensayo_malla` prepara una malla temporal y la muestra con un modificador Geometry Nodes exclusivo de la vista. Exige una malla de fondo deseleccionada, de sombreado uniforme y geometría estática. Rechaza materiales, UV, atributos no admitidos, animación de la malla, modificadores previos y geometría suelta. El piloto admite hasta un millón de vértices y un millón de triángulos. Retira los datos temporales al salir del ensayo o recibir una excepción. Se usa en recorridos controlados sin edición, selección manual ni guardado. Aún falta la integración interactiva con el complemento de los alumnos.
- **Render.** La prueba sin ventana cuenta los triángulos que evalúa Blender, comprueba la restauración tras interrupción y compara las imágenes RGBA8 de Cycles antes, durante y después. Un control fuerza la copia en el render y exige que la imagen cambie. En Blender 4.3.2 sobre Linux, la esfera pasó de 20 480 a 5 120 triángulos en la vista. El render de 96 × 96 píxeles coincidió en las tres fases.
- **Fluidez.** La prueba con ventana usa una esfera de 81 920 triángulos junto al cubo. Repite tres veces original → copia → original restaurado, con ocho dibujos de calentamiento y 120 intervalos por fase. `GEODA_VISTA` muestra las nueve mediciones P95 en microsegundos. Para recomendar el ajuste aún se necesitan máscaras y rasgos visuales de la práctica, junto con medidas del equipo objetivo. El render de la esfera verifica el aislamiento del render final.

## Ejecutable de Windows

El artefacto `Geoda-Windows-x64` del workflow Geoda C++17 contiene `Geoda.exe`, el motor en `lib/geoda_vista.dll` y su adaptador de Blender. Extrae la carpeta completa. Un doble clic abre una instancia nueva de Blender con la escena de inicio. Para probar en un archivo propio utiliza `Geoda.exe --escena "ruta al archivo.blend"`. El informe se guarda en Documentos/Geoda. Cada bloque compara la escena con la esfera original añadida, su copia simplificada y la esfera restaurada. Los 1 080 intervalos y el identificador de la GPU permanecen en el equipo. El resultado incluye una tabla TXT y los datos JSON. [Opciones del ejecutable](windows/LEEME.txt).

## Actualizar el núcleo por separado

Desde el motor 1.1.0, el lanzador y Blender consultan la versión y las funciones disponibles al cargar la biblioteca. Se puede probar una DLL en una carpeta aparte y volver a la incluida en el paquete en el siguiente arranque.

```powershell
.\Geoda.exe --motor "C:\Geoda\candidato\geoda_vista.dll" --autoprueba
.\Geoda.exe --motor "C:\Geoda\candidato\geoda_vista.dll" --escena "C:\Escenas\diorama.blend"
.\Geoda.exe --autoprueba
```

El núcleo básico mide una órbita y guarda su P95. El núcleo con mallas además ejecuta la comparación en tres bloques. El JSON identifica el modo, la versión del motor y la ABI. Los informes anteriores pueden carecer del campo `motor`; una DLL v1 anterior que funciona con el adaptador actualizado figura con `version: null`.

El punto de consulta `geoda_consultar_motor_v1(abi, capacidades)` publica la versión de compilación y las capacidades de esa ABI. Para añadir una operación compatible se reserva un bit nuevo y se exporta su símbolo versionado. Los consumidores ignoran bits desconocidos. Los tipos y firmas v1 se mantienen para los clientes ya distribuidos; un cambio incompatible requiere otra ABI. El cliente rechaza una consulta incompatible antes de iniciar el ensayo. Las bibliotecas anteriores a la consulta se reconocen por los símbolos v1 que ya distribuía Geoda.

## Integración pendiente

Las [mediciones físicas en la laptop y la bitácora hasta 1.1.0](../laboratorio/2026-12-06/README.md) registran intervalos entre dibujos en Blender con ventana. Quedan pendientes el costo de captura en equipos de aula y la integración con el complemento distribuido. La [sonda de G7B](../../sonda/g7b_sonda.py) entrega hoy el promedio de un bloque de redibujados. Para calcular este P95 hacen falta los intervalos individuales. La recomendación queda local al experimento; la publicación de evidencia pasa por el flujo de G7B. [Diseño acordado](../../docs/GEODA_RESPONSABILIDADES.md).
