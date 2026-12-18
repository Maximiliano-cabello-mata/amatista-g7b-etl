# Simulación del controlador Geoda sobre el caso con mayor cobertura

**29 de noviembre de 2026 · Resultado.** Con la evidencia real disponible, Geoda debe abstenerse de recomendar un ajuste para la vista 3D. El caso con más observaciones procede de un benchmark de render y emplea Blender 3.1. El experimento de sensibilidad identifica en qué condiciones una futura intervención sí justificaría cambiar la vista.

## 1. Qué sabemos del equipo

Fuente: exportación de G7B para Power BI, basada en el snapshot de Blender Open Data del 22 de noviembre de 2026. Se contaron las 56,458 filas de combinaciones y se sumó su frecuencia, obteniendo 1,050,137 mediciones. La clave de cada fila identifica modelo de dispositivo y backend, versión de Blender y escena. Una medición no identifica una computadora física única. La RTX 4090 con OptiX lidera si se suman todas las escenas y versiones (27,105); el mayor número para una combinación individual corresponde a la RTX 3090 con OptiX en Blender 3.1, con empate en tres escenas.

| Escena | Mediciones | P25 | Mediana | P75 | Modelo G7B | Diferencia frente a la mediana |
|---|---:|---:|---:|---:|---:|---:|
| Classroom | 1,818 | 1,361.690 | 1,562.240 | 1,582.525 | 1,510.718 | −3.30 % |
| Junkshop | 1,818 | 1,574.344 | 1,811.340 | 1,830.674 | 1,601.530 | −11.58 % |
| Monster | 1,818 | 2,778.279 | 3,170.071 | 3,197.853 | 2,729.436 | −13.90 % |

Las cifras de rendimiento son muestras de Cycles por minuto. Los cuartiles describen la dispersión observada. La predicción del archivo es un valor ajustado sobre el conjunto de datos. Su diferencia respecto de la mediana de esta celda no es una validación independiente ni representa ganancia de Geoda.

El complemento de Amatista exige Blender 4.2 o posterior. Para la misma RTX 3090 con OptiX, la versión compatible mejor cubierta es Blender 4.5, con 630 mediciones por escena. Si se permite elegir otra GPU, la RTX 5090 con OptiX en Blender 4.5 tiene 1,555 por escena. Ambas fuentes siguen midiendo render. Faltan series de tiempos de la vista en movimiento y comparaciones de calidad con el ajuste encendido y apagado.

## 2. Qué simulamos

Se ensayó la política C++17 del prototipo sin modificarla. Se recorrieron cuatro valores iniciales de P95 (30, 40, 50 y 70 ms) y 101 posibles fracciones modificables (0 % a 100 %, en pasos de un punto). En cada escenario se hicieron tres comparaciones A–B–A′ de 120 intervalos por ventana. A′ reproduce la distribución inicial tras restaurar el ajuste. En la cuadrícula principal la geometría tiene Dice 0.90 y los rasgos educativos están intactos.

Se usa la hipótesis **B = A · (1 − f/2) + 0.4 ms**, aplicada a cada intervalo. A es la duración original, f la fracción de ese tiempo que puede modificar el ajuste y 0.4 ms es el costo supuesto de aplicar el control por cuadro. Se supone que el ajuste reduce a la mitad esa fracción. Es una sensibilidad determinista: ni f ni el costo del motor ni el P95 de la RTX 3090 están medidos en el snapshot. El porcentaje de casos aceptados no estima una probabilidad real.

| P95 inicial | Primera fracción que pasa en la cuadrícula | Interpretación |
|---|---:|---|
| 30 ms | Ninguna | La referencia ya satisface la meta. |
| 40 ms | 36 % | A 35 % quedan 33.4 ms; a 36 %, 33.2 ms. |
| 50 ms | 69 % | A 68 % quedan 33.4 ms; a 69 %, 33.15 ms. |
| 70 ms | Ninguna | Incluso acelerando a la mitad todo el cuadro quedan 35.4 ms. |

Ejemplo: partiendo de 40 ms, si el 40 % del cuadro admite esa reducción, el P95 baja a 32.4 ms, una mejora temporal del 19 %. El controlador recomienda el ajuste. En tres controles adicionales se usó el mismo ejemplo y se modificó solo el último bloque. Con Dice 0.75 lo descarta por calidad; con un nuevo tirón de 180 ms lo descarta por la pausa; con un P95 restaurado que baja a 32 ms se abstiene por deriva. Dos controles de falta de datos verifican la abstención por incompatibilidad o, aun con permiso, por falta de mediciones locales.

## 3. Reproducción y prueba pendiente

- `render_observado.csv` recoge los empates máximos y alternativas compatibles, con medianas, cuartiles, modelo y frecuencias. `resumen.json` contiene el hash SHA-256 de la tabla de entrada.
- `sensibilidad_vista.csv` contiene los 404 resultados. `simulacion.hpp` genera las ventanas y llama a la función original de `geoda.hpp`. `comprobar.cpp` verifica en evaluación constante de C++17 las 404 salidas contra los valores calculados independientemente con la ecuación y cinco controles. Clang 14 comprobó las aserciones con cero errores. Esta ejecución evalúa lógica; no mide el tiempo físico que tarda el controlador.
- Para reproducir sin el dataset, compilar `comprobar.cpp` con un compilador de C++17. Por ejemplo, `g++ -std=c++17 -O2 comprobar.cpp -o comprobar`. Para regenerar también la selección desde el snapshot original, ejecutar `python reproducir.py C:/TeoriaG7B/datos`.
- La primera prueba física comparable sería una RTX 3090 con Blender 4.5, misma escena y recorrido de cámara, perfil fijo frente a un solo ajuste y restauración. Medir intervalos individuales de la vista, rasgos protegidos y costo real de instrumentación. Eso permitirá estimar cuánto trabajo puede reducirse realmente.

[Modelo de G7B](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/blob/main/analisis/teoria_rendimiento/teoria.py) · [Regla de evidencia para la vista](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/blob/main/docs/GEODA_KERNEL.md) · [Manifiesto de Blender de Amatista](https://github.com/Maximiliano-cabello-mata/amatista-motor-/blob/main/addon/amatista_blender/blender_manifest.toml)

