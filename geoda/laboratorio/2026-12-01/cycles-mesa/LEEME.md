# Dos ensayos de render final de Geoda

Blender 5.2.3 LTS, Cycles en CPU con cuatro hilos, mesa de prueba generada por el script a 240 × 160, PNG RGB de 8 bits. Son renders ejecutados con Blender sobre una escena construida para el laboratorio. Hay un solo entorno. La clasificación de hardware del aula, el uso máximo de RAM y la evaluación perceptual con alumnos quedan pendientes.

**Imagen fija.** A usa 128 muestras por píxel. B usa hasta 128 con muestreo adaptativo de Cycles, mínimo 8 y umbral de ruido 0.035. Ambos usan la semilla 42 y el mismo encuadre y configuración de color. La referencia usa 512 muestras fijas y semilla 197. El tiempo incluye producir y escribir el PNG. El primer render de referencia sirve de calentamiento. Cuatro comparaciones alternan AB y BA en el mismo proceso, recreando la escena para cada render. Se compara SSIM en RGB de salida con ventana gaussiana 11 × 11, sigma 1.5 y rango [0,1]. Las regiones están declaradas en fija.json. La regla de este piloto pide SSIM ≥0.95 en cada región, caída de hasta 0.005 frente al perfil fijo en cada una, ahorro mediano emparejado ≥10 % y mejora de tiempo en al menos tres de los cuatro pares. Estos límites requieren calibración para otros entregables. La referencia y el análisis de calidad son costos de validación en laboratorio y no entran en el ahorro cronometrado.

**Secuencia.** Cuatro encuadres consecutivos con movimiento de cámara, 12 muestras fijas, semilla 42. Se compara la misma secuencia con datos persistentes apagados y encendidos. Un render previo calienta Blender. Cada tramo arranca con una escena recreada, incluye su primer cuadro y termina tras escribir el cuarto PNG. Se cotejaron las huellas SHA-256 de los píxeles RGB decodificados de las 16 parejas de imágenes.

**Lectura de resultados.** resumen.json contiene las medianas y los ahorros emparejados. mediciones.json y fija.json conservan los datos por corrida. El ahorro mediano se calcula sobre cuatro porcentajes emparejados, por lo que puede diferir del porcentaje calculado a partir de dos medianas de tiempo.

**Reproducción.** Extraer en una carpeta de trabajo y ejecutar ambos scripts con Blender 5.2.3. Los scripts reconstruyen las escenas y dejan sus imágenes y mediciones en una carpeta llamada salida.

```sh
blender -b -t 4 --factory-startup --python-exit-code 2 --python ensayo.py
blender -b -t 4 --factory-startup --python-exit-code 2 --python imagen_fija.py
```
