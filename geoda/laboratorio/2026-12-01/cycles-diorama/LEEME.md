# Geoda · Render final del diorama de Amatista

En el AMD Ryzen 5 7520U with Radeon Graphics, pasar de cuatro hilos fijos a la selección automática de Blender dio un ahorro mediano emparejado del **24.57%**. El modo automático terminó antes en 4 de cuatro pares. En 4 pares se obtuvieron exactamente los mismos valores RGB en toda la imagen de entrega.

| Par | Orden | A · Cuatro hilos (s) | B · Automático (s) | Ahorro de B | Píxeles distintos |
|---|---|---:|---:|---:|---:|
| 1 | AB | 28.86 | 22.16 | 23.22% | 0 |
| 2 | BA | 31.40 | 21.71 | 30.85% | 0 |
| 3 | BA | 29.78 | 25.51 | 14.34% | 0 |
| 4 | AB | 28.57 | 21.16 | 25.93% | 0 |

La mediana pasó de 29.32 a 21.93 s. El ahorro emparejado se calcula dentro de cada par antes de tomar la mediana. La regla definida en el ensayo exige 10% de ahorro mediano, al menos tres victorias y cero píxeles distintos en cada par. Resultado de esa regla: **cumplida**.

## Condiciones

La escena reproduce las piezas, dimensiones, colores, cámara y luces de la ficha local de Amatista Motor 7.1.0, «Tu diorama en la galería», versión 3. El archivo referencia.json conserva esos datos y la huella del archivo de la práctica del que se extrajeron. El ensayo fija una lente de 32 mm, el ambiente y una resolución de entrega de 1280 × 720. Es una reconstrucción de la referencia del curso. El equipo medido tenía 8 procesadores lógicos. Su pertenencia a un aula queda por confirmar.

Blender 5.2.3 LTS, Cycles en CPU, 32 muestras fijas, semilla 42, eliminación de ruido OpenImageDenoise en CPU y salida PNG RGB de 8 bits. El único ajuste entre A y B fue el modo de hilos. El ensayo mide desde el inicio del render hasta la escritura del PNG. La apertura de Blender, la creación de la escena y el cálculo de las huellas quedan fuera del cronómetro. Se calentó cada perfil una vez y luego se alternó cuál abría el par. La temperatura del procesador y la carga de otras aplicaciones quedaron sin instrumentar.

La comparación comprueba cada uno de los 921 600 píxeles después de decodificar el PNG. La referencia de calidad es el render de la misma práctica a cuatro hilos. Windows informó 7,817,785,344 bytes de memoria física utilizable (7.28 GiB) en el equipo de la prueba. El resultado permite evaluar si conviene retirar ese límite en este equipo. El modo automático forma parte de Blender. Una mejora propia de Geoda sobre una instalación con el modo automático activo requiere otra comparación.

## Reproducir

Desde una copia de esta carpeta con permiso de escritura, ejecuta el siguiente comando con Blender 5.2.3. El script genera una nueva carpeta bajo salida con el archivo .blend, los diez PNG y las mediciones completas. Cada corrida queda en una carpeta con su propia marca de tiempo.

```sh
blender -b --factory-startup --python-exit-code 2 --python ensayo.py
```

El archivo imagenes.tar.xz contiene el modelo y los diez PNG del ensayo. El archivo mediciones.json está junto al script. Los nombres A y B de los PNG se corresponden con la tabla y con mediciones.json.
