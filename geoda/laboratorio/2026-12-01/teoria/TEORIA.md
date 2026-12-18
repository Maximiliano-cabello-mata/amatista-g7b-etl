# Geoda · Teoría del control adaptativo de la vista 3D

**Hipótesis de trabajo v0.1 · 29 de noviembre de 2026**

Una acción es útil para una práctica si reduce de forma repetible el tiempo de cuadro en interacción activa, conserva los rasgos que enseña la práctica y deja al alumno recuperar su configuración original. La unidad de evidencia es una combinación de equipo, versión de Blender, escena, recorrido, acción y ajuste original. Un resultado en esa combinación propone un ensayo en otro equipo.

## 1. Qué recibe el motor

El planificador de Geoda entrega un candidato a partir de una huella técnica, una tarea y un perfil con procedencia `base`, `provisional` o `confiable`. Los contratos vigentes incluyen `g7b.huella/1`, `g7b.perfil/1` y `g7b.plan/1`. En el archivo público consultado, las recomendaciones están deshabilitadas. El paquete distribuible del PR #26 sigue en propuesta. Un adaptador puede iniciar el experimento con una regla local versionada.

La decisión de intervenir requiere tres entradas adicionales: intervalos locales entre cuadros de la vista activa, evidencia visual de la misma escena y límites de la tarea. El modelo de costos aporta una hipótesis inicial. Un benchmark de render en muestras por minuto por sí solo no predice la fluidez al girar la cámara.

| Dato | Quién lo produce | Uso |
|---|---|---|
| Equipo, programa, versión y perfil con evidencia | Geoda y adaptador local | Filtrar candidatos por compatibilidad y explicar su origen. |
| Operación lenta y ajuste permitido | Práctica y adaptador de Blender | Ensayar una sola propiedad reversible de previsualización. Una práctica de iluminación puede exigir conservar las sombras. |
| Intervalos entre cuadros | Instrumentación de la vista en movimiento | Medir el efecto con un reloj monotónico, mismo punto de captura y mismas unidades. Separar precarga, calentamiento, reposo y cambios deliberados del alumno. |
| Referencia visual y rasgos protegidos | Autor de la práctica y adaptador de evaluación | Comparar en encuadres fijos y comprobar requisitos educativos. Una máscara de silueta sirve para geometría; una tarea de color o iluminación exige otro indicador validado. |
| Valor previo y revisión de la propiedad | Adaptador | Restaurar únicamente un valor que todavía pertenezca al ensayo. Si el alumno toma control, cancelar, respetar su edición e invalidar el bloque. |

La sonda de G7B mide en Blender con ventana la duración total de 30 redibujados. Con ese agregado se puede calcular una tasa media. Para este prototipo el adaptador debe capturar intervalos individuales durante una interacción activa y comprobar qué representa el evento de cuadro en ese equipo. El tiempo de un callback aislado tampoco acredita el instante de presentación en pantalla.

## 2. Formulación

El estado observado es **x = (equipo, versión, tarea, escena, vista, ajuste vigente)**. Sea **a₀** la configuración original y **a** un ajuste candidato. El conjunto admisible de acciones depende de x. Inicialmente se evalúa un candidato por experimento. La regla selecciona la configuración original si el ensayo no justifica un cambio.

**Fluidez.** Sea tᵢ la marca de tiempo monotónica de un cuadro. Medimos dᵢ = tᵢ − tᵢ₋₁, en microsegundos. Se requieren 121 marcas para 120 intervalos positivos. Ordenando los intervalos de menor a mayor, el percentil por rango más cercano es **P95 = d₍⌈0.95 × 120⌉₎ = d₍₁₁₄₎**. El presupuesto nominal de 30 FPS es **T = 1 000 000 / 30 µs**. Exigir P95 ≤ T es un criterio de cola más estricto que pedir 30 FPS de media. Hasta seis intervalos lentos pueden quedar fuera de este percentil; también comprobamos el máximo.

**Calidad geométrica.** En cada región protegida j, el autor fija una máscara de referencia y un procedimiento para obtener la máscara candidata con la misma cámara, resolución y regla de segmentación. VP, FP y FN son los píxeles coincidentes, extra y faltantes. Usamos la similitud de Dice:

$$
Q_j = \frac{2\,VP_j}{2\,VP_j+FP_j+FN_j}, \qquad Q = \min_j Q_j.
$$

Una referencia vacía invalida la medición. Cada umbral se aplica a la peor región de las vistas declaradas. Se comprueban también los rasgos obligatorios mediante un indicador H, por ejemplo que sigan visibles las ruedas y que se conserven sus transformaciones. **Q ≥ 0.80 y H verdadero** permiten aprobar la geometría en este prototipo. Ese 0.80 representa solapamiento de máscaras bajo esta métrica. El objetivo general del proyecto de preservar un 80 % de calidad visual requiere definir métricas adicionales cuando importan textura, sombras o color.

**Efecto y deriva.** En cada uno de tres bloques se repite la misma trayectoria después del calentamiento, con el modo de vista y la escena fijados. Se mide A con la configuración original, B con una intervención y A′ después de verificar la restauración. Llamemos A, B y A′ a sus P95:

$$
b=\min(A,A'),\quad D=|A-A'|,\quad G=b-B,\quad g=G/b.
$$

Usar la más rápida de las dos referencias evita inflar la ganancia por un arranque lento. El control A′ revela parte de la deriva por temperatura, caché o cambios de carga. El diseño A–B–A′ por sí solo no identifica todas las causas posibles.

## 3. Regla de decisión del prototipo

Los siguientes parámetros son propuestas de laboratorio. Deben fijarse antes del ensayo y calibrarse con datos de N1/N2. La meta de 30 FPS procede del proyecto. El tamaño de ventana, número de bloques, márgenes y veto de pausas son decisiones de esta versión.

| Condición en cada bloque | Regla inicial |
|---|---|
| Comparabilidad | Misma tarea, equipo, versión, escena, vista y recorrido, sin edición manual. Restauración comprobada y tres ventanas completas. |
| Necesidad y estabilidad | b > T + 2 ms y D / b ≤ 0.10. En la banda de tolerancia se conserva el original. |
| Beneficio mínimo | g ≥ 0.10 y B ≤ T. Una mejora parcial se puede investigar, aunque esta política exige alcanzar la meta para recomendar. |
| Tirón aislado | Descartar si el peor cuadro de B supera 100 ms **y** supera el peor cuadro de ambas referencias. |
| Calidad | Todas las regiones válidas, Q ≥ 0.80 y H verdadero. |

**Recomendar** exige que pasen los tres bloques. **Descartar** indica que el ajuste incumplió un criterio medido de desempeño o calidad. **Abstenerse** indica falta de necesidad, permiso, comparabilidad, estabilidad o datos. Se informa del primer motivo detectado y del número de bloque. Tras A′ el valor original ya está restaurado. Una recomendación autoriza al adaptador a **proponer** reaplicar la acción después de comprobar que el contexto y la propiedad conservan su revisión. El núcleo de referencia solo calcula la decisión.

La meta formal del proyecto contempla partir de menos de 15 FPS y llegar a 30 FPS o más con calidad conservada. Para demostrar ese hito, registrar adicionalmente FPS medios reales en A, B y A′, calculados como número de intervalos dividido por tiempo total en segundos. La admisión al experimento por P95 también permite estudiar equipos con tirones aunque su media ya sea superior a 15.

## 4. Ejemplo reproducible

Escena propuesta: un tren de juguete en vista sólida. Se ensaya una opción de sombreado secundaria para una práctica de colocación de piezas. La trayectoria tiene los mismos encuadres para evaluar ruedas, ejes y silueta. Los valores siguientes son **sintéticos** y los tres bloques del caso base los repiten deliberadamente para verificar los límites de decisión.

| P95 A | P95 B | P95 A′ | Deriva | Ganancia conservadora | Peor región | Resultado |
|---:|---:|---:|---:|---:|---:|---|
| 72 ms | 31 ms | 70 ms | 2 ms | 39 ms, 55.7 % | VP 90, FP 10, FN 10 → 0.90 | Recomendar si los rasgos se conservan. |
| 72 ms | 31 ms | 40 ms | 32 ms | 9 ms, 22.5 % | 0.90 | Abstenerse. La base restaurada difiere demasiado. |
| 72 ms | 31 ms | 70 ms | 2 ms | 39 ms, 55.7 % | 0.79 | Descartar. Se perdió demasiado detalle. |

Si solo un cuadro de B tarda 180 ms y los demás 31 ms, el P95 seguirá siendo 31 ms. En el ejemplo base las referencias nunca superan 72 ms. El veto de pausas detecta ese caso.

## 5. Algoritmos en C++17

- **`geoda.hpp`** contiene la función pura `geoda::evaluar(const Experimento&)`. Recibe tres bloques A–B–A′ en microsegundos, evidencia visual y permisos verificados por el adaptador. Los arreglos de máscaras deben vivir durante la llamada. Usa memoria fija para los tiempos y devuelve decisión, motivo y bloque. Se integra sin red, sin dependencias externas y sin leer o escribir la escena.
- **`p95`** conserva en orden los siete intervalos mayores al recorrer una ventana. El séptimo mayor es el rango 114. Para n intervalos y k posiciones conservadas, el costo es O(nk) y la memoria auxiliar O(k); aquí k = 7. El cálculo de Dice usa enteros de 64 bits para comparar exactamente con 4/5.
- **`pruebas.cpp`** contiene un ejemplo de construcción de entradas y 18 comprobaciones de compilación con datos sintéticos. Incluyen percentil y empates, último bloque defectuoso, máscara vacía, exactitud del 80 %, datos faltantes, regresión y un tirón escondido por el P95. El programa termina con código de salida 0 si el ejemplo principal recomienda el ajuste.

Con GCC o Clang, en la carpeta descomprimida:

```sh
g++ -std=c++17 -O2 -Wall -Wextra -pedantic pruebas.cpp -o prueba_geoda
./prueba_geoda
```

En la consola de desarrollo de Visual Studio:

```bat
cl /std:c++17 /EHsc /constexpr:steps2000000 pruebas.cpp /Fe:prueba_geoda.exe
prueba_geoda.exe
```

## 6. Qué tendría que demostrar Blender

Fijar un equipo compatible, una práctica, una propiedad reversible y la trayectoria de cámara. Medir también el costo de instrumentar el motor con pasadas equivalentes con y sin instrumentación. Conservar identificadores de versión, configuración original y contexto técnico junto al registro antes/después. Verificar que el archivo del alumno, sus objetivos y su salida final se preservan. En una prueba posterior, alternar o aleatorizar el orden de ensayos entre sesiones independientes y comparar con la configuración fija. Tres bloques de una misma sesión aportan repetibilidad local; los intervalos de fotogramas correlacionados no representan cientos de equipos independientes.

Para cada equipo nuevo se empieza con una hipótesis. Una regla se extendería a otros equipos solo después de reproducirse en las versiones y tareas para las que se pretende recomendarla.

## Fuentes de diseño

- [Contratos de Geoda](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/blob/main/geoda/contratos.py) y [planificador actual](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/blob/main/geoda/planificador.py).
- [Decisión de arquitectura sobre el motor adaptativo](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/blob/main/docs/GEODA_RESPONSABILIDADES.md), [sonda de Blender](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/blob/main/sonda/g7b_sonda.py) y [objetivo oficial de Geoda](https://github.com/Maximiliano-cabello-mata/amatista-recuperada-20261106/blob/recuperacion/BASE.md).
- [Archivo de estado público](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/blob/main/publicacion/geoda.json) y [propuesta del paquete distribuible](https://github.com/Maximiliano-cabello-mata/amatista-g7b-etl/pull/26), consultados el 29 de noviembre de 2026.
- [NIST/SEMATECH, diseño de experimentos por bloques](https://www.itl.nist.gov/div898/handbook/pri/section3/pri332.htm). Fundamenta agrupar condiciones comparables; los umbrales y la regla A–B–A′ de esta propuesta son decisiones de diseño de Geoda.
