#ifndef GEODA_VISTA_V1_H
#define GEODA_VISTA_V1_H
#include <stdint.h>

#if defined(_WIN32) && defined(GEODA_CONSTRUIR_VISTA)
#define GEODA_API __declspec(dllexport)
#elif defined(_WIN32)
#define GEODA_API __declspec(dllimport)
#else
#define GEODA_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint64_t us, contexto;
    uint32_t en_movimiento;
} GeodaMarcaV1;

typedef struct {
    uint32_t intervalos[120], cantidad;
} GeodaVentanaV1;

typedef struct {
    uint32_t aciertos, extras, faltantes;
} GeodaRegionV1;

typedef struct {
    GeodaVentanaV1 original, ensayo, restaurada;
    const GeodaRegionV1 *regiones;
    uint32_t cantidad_regiones, rasgos_intactos, comparable;
} GeodaBloqueV1;

typedef struct {
    const char *decision, *motivo;  /* Literales de la biblioteca. */
    uint32_t bloque;
} GeodaResultadoV1;

/* Un recorrido de hasta 121 marcas. Devuelve P95 en us, o cero si falta evidencia. */
GEODA_API uint32_t geoda_medir_v1(const GeodaMarcaV1 *marcas, uint32_t cantidad,
                                  GeodaVentanaV1 *salida);
/* Los punteros de entrada solo deben vivir durante la llamada. */
GEODA_API GeodaResultadoV1 geoda_evaluar_v1(const GeodaBloqueV1 *bloques,
                                             uint32_t cantidad, uint32_t permitida);
#ifdef __cplusplus
}
#endif
#endif
