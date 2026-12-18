#ifndef GEODA_MALLA_V1_H
#define GEODA_MALLA_V1_H

#include "vista_v1.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint32_t vertices, triangulos;
    float error_relativo;
} GeodaMallaV1;

/* Malla triangular estática, posiciones XYZ contiguas. Los búferes de salida
   deben ser independientes y tener la misma capacidad que sus entradas.
   Devuelve 1 al obtener una reducción, 0 si el límite de error la impide,
   -1 para datos inválidos y -2 si no hay memoria. Solo se usa la salida con 1. */
GEODA_API int geoda_simplificar_v1(const float *xyz, uint32_t vertices,
                                   const uint32_t *indices, uint32_t triangulos,
                                   uint32_t objetivo, float error_maximo,
                                   float *xyz_salida, uint32_t *indices_salida,
                                   GeodaMallaV1 *resultado);

#ifdef __cplusplus
}
#endif
#endif
