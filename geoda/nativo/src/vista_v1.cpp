#include "geoda/captura.hpp"
#include "geoda/vista_v1.h"
#include <algorithm>
#include <vector>

namespace {
using namespace geoda;
static_assert(cuadros == 120 && repeticiones == 3, "La ABI v1 fija estas dimensiones");

Ventana importar(const GeodaVentanaV1& fuente) {
    Ventana ventana{};
    if (fuente.cantidad == cuadros) {
        std::copy_n(fuente.intervalos, cuadros, ventana.intervalos);
        ventana.cantidad = cuadros;
    }
    return ventana;
}

GeodaResultadoV1 resultado(Resultado r) {
    const char* decision = "abstenerse";
    if (r.decision == Decision::recomendar) decision = "recomendar";
    if (r.decision == Decision::descartar) decision = "descartar";
    const char* motivo = "datos_insuficientes";
    switch (r.motivo) {
        case Motivo::sin_permiso: motivo = "sin_permiso"; break;
        case Motivo::datos_insuficientes: break;
        case Motivo::contexto_distinto: motivo = "contexto_distinto"; break;
        case Motivo::calidad_insuficiente: motivo = "calidad_insuficiente"; break;
        case Motivo::base_inestable: motivo = "base_inestable"; break;
        case Motivo::sin_necesidad: motivo = "sin_necesidad"; break;
        case Motivo::mejora_insuficiente: motivo = "mejora_insuficiente"; break;
        case Motivo::objetivo_incumplido: motivo = "objetivo_incumplido"; break;
        case Motivo::pausa_nueva: motivo = "pausa_nueva"; break;
        case Motivo::cumple: motivo = "cumple"; break;
    }
    return {decision, motivo, r.bloque};
}
}

uint32_t geoda_medir_v1(const GeodaMarcaV1* marcas, uint32_t cantidad, GeodaVentanaV1* salida) {
    if (!salida) return 0;
    *salida = {};
    if (!marcas || cantidad > geoda::cuadros + 1) return 0;
    geoda::CapturaVista captura;
    for (uint32_t i = 0; i < cantidad; ++i) {
        const auto& m = marcas[i];
        if (m.en_movimiento > 1) return 0;
        captura.registrar(m.us, m.contexto, m.en_movimiento == 1);
    }
    const auto& ventana = captura.ventana();
    std::copy_n(ventana.intervalos, ventana.cantidad, salida->intervalos);
    salida->cantidad = ventana.cantidad;
    return geoda::p95(ventana);
}

GeodaResultadoV1 geoda_evaluar_v1(const GeodaBloqueV1* bloques, uint32_t cantidad, uint32_t permitida) {
    using namespace geoda;
    Experimento experimento{};
    if (permitida != 1) return resultado(evaluar(experimento));
    const GeodaResultadoV1 incompleto{"abstenerse", "datos_insuficientes", 0};
    if (!bloques || cantidad != repeticiones) return incompleto;
    experimento.accion_compatible_y_permitida = true;
    std::vector<Mascara> mascaras[repeticiones];
    try {
        for (unsigned i = 0; i < cantidad; ++i) {
            const auto& b = bloques[i];
            if ((b.cantidad_regiones && !b.regiones) || b.rasgos_intactos > 1 || b.comparable > 1)
                return {"abstenerse", "datos_insuficientes", i + 1};
            auto& nativo = experimento.bloques[i];
            nativo.original = importar(b.original);
            nativo.ensayo = importar(b.ensayo);
            nativo.restaurada = importar(b.restaurada);
            nativo.comparable = b.comparable == 1;
            auto& regiones = mascaras[i];
            regiones.reserve(b.cantidad_regiones);
            for (unsigned j = 0; j < b.cantidad_regiones; ++j) {
                const auto& r = b.regiones[j];
                regiones.push_back({r.aciertos, r.extras, r.faltantes});
            }
            nativo.calidad = {regiones.data(), b.cantidad_regiones, b.rasgos_intactos == 1};
        }
        return resultado(evaluar(experimento));
    } catch (...) { // Ninguna excepción de C++ debe cruzar la interfaz C.
        return incompleto;
    }
}
