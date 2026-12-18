# Prueba del núcleo C++17 dentro de Blender

El 1 de diciembre de 2026, Blender 4.5.0 dibujó una órbita en Ubuntu 24.04 con pantalla virtual. El adaptador registró una marca por dibujo observado y pasó las 121 marcas a la biblioteca compartida. El controlador obtuvo 120 intervalos y un P95 de **41.018 ms**. Como solo había recibido la fase original, respondió `abstenerse / datos_insuficientes` en el bloque 1. La cadencia incluye el temporizador de la prueba y el dibujo de la vista virtual.

| Revisión | Cambio comprobado |
|---|---|
| [0832f10](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/commit/0832f103aef62a696adbe9b5b1fd1232775175ed) | Controlador C++17 y captura de tiempos por vista. |
| [bd7cbd4](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/commit/bd7cbd44004042921ae0c13b28ae5cda74fa3ea1) | Biblioteca compartida, interfaz C versionada, adaptador Python con ctypes y casos de integración. |
| [c1b1153](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/commit/c1b115326bd3d6240335a9ccaa71d6d207a903ea) | Prueba con la distribución oficial de Blender 4.5 LTS en Linux. |

## Resultado por sistema

| Entorno | Qué se ejecutó | Resultado |
|---|---|---|
| Ubuntu 24.04 en GitHub Actions | Compilación, los tres grupos de CTest y la órbita dentro de Blender con renderizado por software | Pasaron los tres grupos. La órbita alcanzó la abstención prevista. [Extracto](ctest-ubuntu.log) · [Trabajo completo](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/actions/runs/46813501119/job/143229305862). |
| Windows Server 2022 en GitHub Actions | Compilación y los tres grupos de CTest | Pasaron los tres grupos. La órbita con ventana se ejecutó en el trabajo de Linux. [Extracto](ctest-windows.log) · [Trabajo completo](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/actions/runs/46813501119/job/143229305432). |
| Windows 11 del laboratorio | Intento de cargar la DLL de la primera compilación desde el Python distribuido con Blender 5.2.3 | El ZIP coincidió con el digest de Actions. Control de aplicaciones bloqueó la carga con WinError 4551 antes de las pruebas. |

Los grupos de CTest fueron `geoda_controlador`, `geoda_captura` y `geoda_interfaz_vista`. El tercero llama a la biblioteca compilada en ocho casos. Comprueba ventana y percentil, reloj/reposo/contexto, recomendación, pérdida en una segunda región visual, restauración no comparable, datos ausentes, permiso y pausa nueva. Las entradas de esos ocho casos son sintéticas. [Casos de la interfaz](../../../nativo/tests/interfaz_vista.py) · [Prueba de la órbita](../../../nativo/tests/blender_vista.py).

## Binarios conservados

Los ZIP son copias de las salidas de GitHub Actions. Las huellas corresponden a los bytes completos de cada ZIP.

| Archivo | Ejecución | SHA-256 |
|---|---|---|
| [Linux](binarios/geoda-vista-ubuntu-24.04.zip) | [46813501119](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/actions/runs/46813501119) | `159bac5b4d21d618cccfc5fca86ac0804be26dd91939f0c802b3f1b1aeb37496` |
| [Windows](binarios/geoda-vista-windows-2022.zip) | [46813501119](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/actions/runs/46813501119) | `6ca0c386fa673b1a1da72f4a1ccf0d15036bdc44a352987f7b0105c4d8274c9e` |
| [Windows, copia del intento local](binarios/geoda-vista-windows-2022-run-46812430944.zip) | [46812430944](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/actions/runs/46812430944) | `62071638d52846615ba6078ec8b98f8d4f75eb5dd0dd570462950cc9519f52a2` |

La guía del núcleo contiene los comandos de CMake, CTest y Blender y describe los umbrales del controlador. [Guía de compilación e integración](../../../nativo/README.md).
