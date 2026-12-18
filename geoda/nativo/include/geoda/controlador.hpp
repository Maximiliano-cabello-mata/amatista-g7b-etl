#ifndef GEODA_CONTROLADOR_HPP
#define GEODA_CONTROLADOR_HPP

namespace geoda {

// Intervalos monotónicos en microsegundos de la misma interacción activa.
using Us = unsigned int;
using EnteroAncho = unsigned long long;
static_assert(sizeof(Us) == 4, "Se requieren enteros de 32 bits para los intervalos");
constexpr unsigned cuadros = 120;
constexpr unsigned repeticiones = 3;

struct Ventana {
    Us intervalos[cuadros]{};
    unsigned cantidad = 0;
};

// Rango más cercano: ceil(0.95 * 120) = 114. Es el séptimo mayor.
// Cero señala una ventana incompleta o inválida; un intervalo debe ser positivo.
constexpr Us p95(const Ventana& ventana) {
    if (ventana.cantidad != cuadros) return 0;
    constexpr unsigned rango = (95 * cuadros + 99) / 100;
    constexpr unsigned cola = cuadros - rango + 1;
    Us mayores[cola]{};
    for (Us intervalo : ventana.intervalos) {
        if (intervalo == 0) return 0;
        for (auto& lugar : mayores) {
            if (intervalo > lugar) {
                const Us desplazado = lugar;
                lugar = intervalo;
                intervalo = desplazado;
            }
        }
    }
    return mayores[cola - 1];
}

constexpr Us peor_intervalo(const Ventana& ventana) {
    Us pico = 0;
    for (Us intervalo : ventana.intervalos)
        if (intervalo > pico) pico = intervalo;
    return pico;
}

// Máscaras binarias de un rasgo visible desde la misma cámara:
// aciertos = intersección; extras = solo en B; faltantes = solo en referencia.
struct Mascara {
    unsigned aciertos = 0;
    unsigned extras = 0;
    unsigned faltantes = 0;
};

struct EvidenciaVisual {
    const Mascara* regiones = nullptr;
    unsigned cantidad = 0;
    bool rasgos_obligatorios_intactos = false;
};

struct Bloque {
    Ventana original;
    Ventana ensayo;
    Ventana restaurada;
    EvidenciaVisual calidad;
    // Lo certifica el adaptador: misma escena, versión, recorrido y tarea,
    // sin intervención manual, y restauración comprobada antes de medir A'.
    bool comparable = false;
};

struct Experimento {
    Bloque bloques[repeticiones]{};
    bool accion_compatible_y_permitida = false;
};

enum class Decision { abstenerse, descartar, recomendar };
enum class Motivo {
    sin_permiso, datos_insuficientes, contexto_distinto, calidad_insuficiente,
    base_inestable, sin_necesidad, mejora_insuficiente, objetivo_incumplido, pausa_nueva,
    cumple
};
struct Resultado {
    Decision decision;
    Motivo motivo;
    unsigned bloque; // 1 a 3; 0 para un resultado global
};

constexpr Resultado evaluar(const Experimento& experimento) {
    if (!experimento.accion_compatible_y_permitida)
        return {Decision::abstenerse, Motivo::sin_permiso, 0};

    for (unsigned i = 0; i < repeticiones; ++i) {
        const Bloque& bloque = experimento.bloques[i];
        const unsigned n = i + 1;
        if (!bloque.comparable)
            return {Decision::abstenerse, Motivo::contexto_distinto, n};
        const Us antes = p95(bloque.original);
        const Us ajuste = p95(bloque.ensayo);
        const Us despues = p95(bloque.restaurada);
        if (!antes || !ajuste || !despues)
            return {Decision::abstenerse, Motivo::datos_insuficientes, n};

        const auto& visual = bloque.calidad;
        if (!visual.regiones || !visual.cantidad)
            return {Decision::abstenerse, Motivo::datos_insuficientes, n};
        if (!visual.rasgos_obligatorios_intactos)
            return {Decision::descartar, Motivo::calidad_insuficiente, n};
        for (unsigned j = 0; j < visual.cantidad; ++j) {
            const Mascara& m = visual.regiones[j];
            if (m.aciertos == 0 && m.faltantes == 0)
                return {Decision::abstenerse, Motivo::datos_insuficientes, n};
            const EnteroAncho doble_interseccion = 2ULL * m.aciertos;
            const EnteroAncho denominador = doble_interseccion + m.extras + m.faltantes;
            if (5 * doble_interseccion < 4 * denominador) // Dice < 0.80
                return {Decision::descartar, Motivo::calidad_insuficiente, n};
        }

        const Us base = antes < despues ? antes : despues;
        const Us deriva = antes > despues ? antes - despues : despues - antes;
        if (10ULL * deriva > base)
            return {Decision::abstenerse, Motivo::base_inestable, n};
        // B = 1 000 000 / 30 us; margen de entrada de 2 ms.
        if (30ULL * base <= 1'060'000ULL)
            return {Decision::abstenerse, Motivo::sin_necesidad, n};
        const Us pico = peor_intervalo(bloque.ensayo);
        if (pico > 100'000 && pico > peor_intervalo(bloque.original) &&
            pico > peor_intervalo(bloque.restaurada))
            return {Decision::descartar, Motivo::pausa_nueva, n};
        if (ajuste >= base)
            return {Decision::descartar, Motivo::mejora_insuficiente, n};
        const Us ganancia = base - ajuste;
        if (10ULL * ganancia < base)
            return {Decision::descartar, Motivo::mejora_insuficiente, n};
        if (30ULL * ajuste > 1'000'000ULL)
            return {Decision::descartar, Motivo::objetivo_incumplido, n};
    }
    return {Decision::recomendar, Motivo::cumple, 0};
}
} // namespace geoda
#endif
