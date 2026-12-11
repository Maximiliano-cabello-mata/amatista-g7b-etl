#ifndef GEODA_NUCLEO_V1_H
#define GEODA_NUCLEO_V1_H
#include "vista_v1.h"

#ifdef __cplusplus
extern "C" {
#endif

enum { GEODA_CAP_VISTA = 1u, GEODA_CAP_MALLA = 2u };

/* Punto de consulta estable. Devuelve la versión del motor (texto ASCII que
   vive mientras la biblioteca esté cargada) y las capacidades para la ABI
   solicitada. Si la ABI es incompatible devuelve NULL y cero capacidades. */
GEODA_API const char *geoda_consultar_motor_v1(uint32_t abi, uint32_t *capacidades);

#ifdef __cplusplus
}
#endif
#endif
