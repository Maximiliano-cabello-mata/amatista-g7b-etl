# Geoda en Blender · bitácora de teoría, render y núcleo C++17

**Del 29 de noviembre al 1 de diciembre de 2026, hora de México.** La primera integración del controlador C++17 leyó una órbita real de Blender y devolvió una decisión. En un ensayo distinto, Cycles terminó el render del diorama un 24.57 % antes al retirar un límite manual de cuatro hilos. La primera medición acredita la comunicación con la vista. La segunda cuantifica un ahorro de una opción de Blender en un equipo y una escena determinados.

| Trabajo | Evidencia | Resultado |
|---|---|---|
| Teoría del controlador | [Hipótesis, ecuaciones y prototipo histórico](teoria/TEORIA.md) | Regla determinista para recomendar, descartar o abstenerse según la fluidez, la calidad y la estabilidad del recorrido. |
| Selección de hardware y simulación | [Resultados RTX 3090](simulacion-rtx3090/RESULTADO.md) · [404 escenarios](simulacion-rtx3090/sensibilidad_vista.csv) | El conjunto agregado permitió seleccionar una GPU y simular condiciones de mejora. La ganancia de FPS en esa GPU sigue sin medición física. |
| Render final de una mesa | [Protocolo](cycles-mesa/LEEME.md) · [Mediciones y decisión](cycles-mesa/resumen.json) | El muestreo adaptativo perdió detalle en la sombra. Reutilizar datos conservó los píxeles y mejoró el tiempo en dos de cuatro pares. |
| Render final de una práctica | [Diorama a 720p](cycles-diorama/LEEME.md) · [Cuatro pares cronometrados](cycles-diorama/mediciones.json) | De 29.32 s a 21.93 s de mediana. Los 921 600 píxeles coincidieron en cada comparación. |
| Núcleo C++17 dentro de Blender | [Código y compilación](../../nativo/README.md) · [Registro y binarios](integracion/README.md) | Tres grupos de pruebas aprobados en ambos sistemas. La órbita produjo 120 intervalos y una abstención por evidencia incompleta. |

## Qué necesita el núcleo para recomendar un ajuste

El adaptador de Blender entrega al núcleo marcas monotónicas en microsegundos. Con 121 marcas consecutivas del mismo movimiento, el núcleo obtiene 120 intervalos y toma el valor que ocupa la posición 114 al ordenarlos. Ese P95 permite ver cuánto tardan los cuadros más lentos del recorrido.

Cada experimento completo requiere tres bloques. En cada bloque se repite el mismo recorrido con el ajuste original (A), una sola propiedad cambiada (B) y el original restaurado (A′). La política compara B con la referencia más rápida de A y A′. Para recomendar, exige en cada bloque al menos 10 % de reducción del P95, alcanzar el presupuesto de 30 FPS y conservar los rasgos obligatorios. Para la geometría exige un coeficiente Dice de al menos 0.80 en cada región protegida. También comprueba la deriva de A a A′ y las pausas nuevas. Una práctica de iluminación necesita una medida específica de sombras o color.

## Qué aportó la simulación

El corte del 22 de noviembre reunió **1 050 137 mediciones de render** en 56 458 combinaciones de dispositivo, backend, versión y escena. La RTX 3090 con OptiX y Blender 3.1 tuvo 1 818 mediciones en cada una de tres escenas. Con Blender 4.5 hubo 630 por escena para la misma GPU. La unidad del benchmark es muestras de Cycles por minuto.

La simulación recorrió cuatro P95 iniciales y 101 fracciones de trabajo modificable. Bajo la hipótesis de reducir a la mitad esa fracción, con un costo adicional de 0.4 ms por cuadro, una base de 40 ms alcanzó el objetivo a partir de una fracción modificable del 36 %. Con una base de 50 ms se necesitó el 69 %. El ejemplo de 40 a 32.4 ms supone una fracción modificable del 40 %. Estos valores salen de la ecuación. Se guardaron la tabla de entrada agregada, el modelo, los resultados por escenario y cinco controles adicionales. [Entrada agregada](simulacion-rtx3090/datos/) · [Resumen de la simulación](simulacion-rtx3090/resumen.json).

## Qué ocurrió en Cycles

| Condición | Tiempo mediano A → B | Ahorro mediano por pares | Calidad y decisión |
|---|---:|---:|---|
| Mesa, imagen fija, 240 × 160. 128 muestras fijas frente a muestreo adaptativo con máximo de 128 | 3.642 → 1.247 s | 67.07 % | La similitud estructural (SSIM) global pasó de 0.949 a 0.932 y la de la sombra de 0.609 a 0.602. El umbral regional era 0.95. Se descartó el candidato. |
| Mesa, secuencia de cuatro cuadros. Datos persistentes apagados y encendidos | 1.392 → 1.312 s por secuencia | 1.72 % | Las 16 parejas de PNG coincidieron píxel por píxel. B ganó dos de cuatro pares. El ahorro fue irregular. |
| Diorama, Ryzen 5 7520U, Blender 5.2.3 LTS, CPU. Cuatro hilos fijos frente a los ocho elegidos por Blender | 29.318 → 21.933 s | 24.57 % | B ganó los cuatro pares, con ahorros del 14.34 % al 30.85 %. Cero píxeles distintos con las mismas 32 muestras y la misma semilla. |

El ahorro se calcula dentro de cada par como `100 × (1 − tiempo_B / tiempo_A)`. Después se toma la mediana de los cuatro porcentajes. Las medianas de las columnas de tiempos se calculan por separado. El diorama reproduce la ficha v3 de «Tu diorama en la galería» a una resolución de ensayo de 1280 × 720. Este resultado respalda probar el modo automático cuando una escena trae un límite manual. La ventaja adicional de Geoda cuando Blender ya usa el modo automático sigue abierta.

## Cómo reproducir y verificar

1. **Simulación.** Desde `simulacion-rtx3090/`, descomprime el CSV con el primer comando y ejecuta el segundo. El script vuelve a generar las dos tablas de resultados, `resumen.json` y `comprobar.cpp`. Se comprobó que los cuatro coincidieran con los publicados al normalizar los finales de línea.

   ```sh
   python -c "import lzma,pathlib; p=pathlib.Path('datos/combinaciones_medidas.csv.xz'); p.with_suffix('').write_bytes(lzma.decompress(p.read_bytes()))"
   python reproducir.py datos
   ```

2. **Renders.** Cada carpeta de Cycles contiene los scripts y el procedimiento para Blender 5.2.3. El archivo `imagenes.tar.xz` de la mesa contiene los 42 PNG, incluida la referencia. El del diorama contiene sus diez PNG y `diorama.blend`. Dentro de cada carpeta se puede extraer con `tar -xf imagenes.tar.xz` y verificar con `sha256sum -c contenido-imagenes.sha256`.
3. **C++ y Blender.** Compilar con CMake y ejecutar CTest según la guía del núcleo. La prueba de la órbita necesita Blender con ventana. Los archivos históricos en `teoria/` y `simulacion-rtx3090/` reproducen la formulación inicial. El controlador que llama Blender se mantiene en [geoda/nativo](../../nativo/).
4. **Integridad.** `SHA256SUMS` recoge las huellas de los archivos de esta entrega tal como están en Git. Para comprobar los bytes exactos se puede usar el ZIP del commit que ofrece GitHub. En los PNG públicos del diorama la etiqueta de procedencia contiene un nombre relativo. En el .blend se sustituyó una ruta personal por una relativa. Se abrió esta copia en Blender y se renderizó de nuevo. El SHA-256 de los píxeles RGB8 coincidió con el de las diez imágenes originales, `19a2a2c7bfee0070aaa611746d8efb37e45bb52620f180688a34c8b78dff9bda`. Los cronometrajes publicados corresponden al ensayo original.

## Qué falta demostrar

En un equipo de aula identificado como N1 o N2 falta medir A, B y A′ con una propiedad reversible y con regiones visuales definidas por la práctica. Para evaluar la meta del proyecto hacen falta también los FPS medios antes y después, el P95, los peores cuadros y el costo de la captura. La integración con el complemento que reciben los alumnos sigue pendiente. El bloqueo 4551 de la DLL en el equipo Windows local quedó registrado en la evidencia de integración.
