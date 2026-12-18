#include "geoda/malla_v1.h"
#include <meshoptimizer.h>
#include <cmath>
#include <new>

static_assert(MESHOPTIMIZER_VERSION == 250, "El piloto usa meshoptimizer v0.25");

int geoda_simplificar_v1(const float* xyz, uint32_t vertices,
                        const uint32_t* indices, uint32_t triangulos,
                        uint32_t objetivo, float error_maximo,
                        float* xyz_salida, uint32_t* indices_salida,
                        GeodaMallaV1* resultado) {
    if (!resultado) return -1;
    *resultado = {};
    constexpr uint32_t limite = 1000000;
    if (!xyz || !indices || !xyz_salida || !indices_salida ||
        vertices < 3 || vertices > limite || triangulos > limite ||
        objetivo == 0 || objetivo >= triangulos ||
        !std::isfinite(error_maximo) || error_maximo < 0 || error_maximo > 1)
        return -1;

    for (uint32_t i = 0; i < 3 * vertices; ++i)
        if (!std::isfinite(xyz[i])) return -1;
    for (uint32_t i = 0; i < 3 * triangulos; ++i)
        if (indices[i] >= vertices) return -1;

    try {
        float error = 0;
        const size_t cantidad = meshopt_simplify(
            indices_salida, indices, 3 * triangulos, xyz, vertices, 3 * sizeof(float),
            3 * objetivo, error_maximo, meshopt_SimplifyLockBorder, &error);
        if (cantidad == 0 || cantidad >= 3 * triangulos) return 0;
        const size_t usados = meshopt_optimizeVertexFetch(
            xyz_salida, indices_salida, cantidad, xyz, vertices, 3 * sizeof(float));
        *resultado = {static_cast<uint32_t>(usados), static_cast<uint32_t>(cantidad / 3), error};
        return 1;
    } catch (const std::bad_alloc&) {
        return -2;
    }
}
