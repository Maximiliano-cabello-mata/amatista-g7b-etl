#include "geoda/nucleo_v1.h"

const char* geoda_consultar_motor_v1(uint32_t abi, uint32_t* capacidades) {
    if (!capacidades) return nullptr;
    *capacidades = 0;
    if (abi != 1) return nullptr;
    *capacidades = GEODA_CAP_VISTA;
#ifdef GEODA_CON_MALLA
    *capacidades |= GEODA_CAP_MALLA;
#endif
    return GEODA_VERSION_MOTOR;
}
