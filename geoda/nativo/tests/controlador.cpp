#include "geoda/controlador.hpp"

using namespace geoda;

constexpr Ventana constante(Us intervalo) {
    Ventana ventana{};
    ventana.cantidad = cuadros;
    for (auto& dato : ventana.intervalos) dato = intervalo;
    return ventana;
}

constexpr Mascara silueta[] = {{90, 10, 10}};
constexpr Mascara dos_regiones[] = {{100, 0, 0}, {79, 21, 21}};
constexpr Mascara justo_ochenta[] = {{80, 20, 20}};
constexpr Mascara referencia_vacia[] = {{0, 12, 0}};

constexpr Experimento ejemplo() {
    Experimento prueba{};
    prueba.accion_compatible_y_permitida = true;
    for (auto& bloque : prueba.bloques) {
        bloque.original = constante(72'000);
        bloque.ensayo = constante(31'000);
        bloque.restaurada = constante(70'000);
        bloque.calidad = {silueta, 1, true};
        bloque.comparable = true;
    }
    return prueba;
}

enum class Caso {
    mejora, sin_permiso, sin_datos, reposo_o_edicion, deriva, base_fluida,
    meta_perdida, regresion, margen_pequeno, ultima_region_mala, rasgo_perdido,
    justo_ochenta, sin_referencia, muestra_cero, sin_mascaras, frontera_fps, tiron
};

constexpr Resultado simular(Caso caso) {
    auto exp = ejemplo();
    auto& bloque = exp.bloques[2]; // Una tercera repetición fallida impide recomendar.
    switch (caso) {
        case Caso::mejora: break;
        case Caso::sin_permiso: exp.accion_compatible_y_permitida = false; break;
        case Caso::sin_datos: bloque.original.cantidad = cuadros - 1; break;
        case Caso::reposo_o_edicion: bloque.comparable = false; break;
        case Caso::deriva: bloque.restaurada = constante(40'000); break;
        case Caso::base_fluida:
            bloque.original = bloque.restaurada = constante(34'000); break;
        case Caso::meta_perdida: bloque.ensayo = constante(40'000); break;
        case Caso::regresion: bloque.ensayo = constante(78'000); break;
        case Caso::margen_pequeno:
            bloque.original = bloque.restaurada = constante(36'000);
            bloque.ensayo = constante(33'000); break;
        case Caso::ultima_region_mala: bloque.calidad = {dos_regiones, 2, true}; break;
        case Caso::rasgo_perdido: bloque.calidad.rasgos_obligatorios_intactos = false; break;
        case Caso::justo_ochenta: bloque.calidad = {justo_ochenta, 1, true}; break;
        case Caso::sin_referencia: bloque.calidad = {referencia_vacia, 1, true}; break;
        case Caso::muestra_cero: bloque.ensayo.intervalos[0] = 0; break;
        case Caso::sin_mascaras: bloque.calidad = {}; break;
        case Caso::frontera_fps: bloque.ensayo = constante(33'334); break;
        case Caso::tiron: bloque.ensayo.intervalos[53] = 180'000; break;
    }
    return evaluar(exp);
}

constexpr bool comprobar(Caso caso, Decision decision, Motivo motivo, unsigned bloque) {
    const auto resultado = simular(caso);
    return resultado.decision == decision && resultado.motivo == motivo &&
           resultado.bloque == bloque;
}

constexpr bool comprobar_percentil() {
    auto v = constante(20'000);
    for (unsigned i = 0; i < 6; ++i) v.intervalos[2 * i] = 80'000;
    if (p95(v) != 20'000) return false;
    v.intervalos[119] = 80'000;
    if (p95(v) != 80'000) return false;
    for (unsigned i = 0; i < cuadros; ++i) v.intervalos[i] = cuadros - i;
    return p95(v) == 114;
}

static_assert(comprobar_percentil(), "Rango 114, empates y cola lenta");
static_assert(comprobar(Caso::mejora, Decision::recomendar, Motivo::cumple, 0));
static_assert(comprobar(Caso::sin_permiso, Decision::abstenerse, Motivo::sin_permiso, 0));
static_assert(comprobar(Caso::sin_datos, Decision::abstenerse, Motivo::datos_insuficientes, 3));
static_assert(comprobar(Caso::reposo_o_edicion, Decision::abstenerse, Motivo::contexto_distinto, 3));
static_assert(comprobar(Caso::deriva, Decision::abstenerse, Motivo::base_inestable, 3));
static_assert(comprobar(Caso::base_fluida, Decision::abstenerse, Motivo::sin_necesidad, 3));
static_assert(comprobar(Caso::meta_perdida, Decision::descartar, Motivo::objetivo_incumplido, 3));
static_assert(comprobar(Caso::regresion, Decision::descartar, Motivo::mejora_insuficiente, 3));
static_assert(comprobar(Caso::margen_pequeno, Decision::descartar, Motivo::mejora_insuficiente, 3));
static_assert(comprobar(Caso::ultima_region_mala, Decision::descartar, Motivo::calidad_insuficiente, 3));
static_assert(comprobar(Caso::rasgo_perdido, Decision::descartar, Motivo::calidad_insuficiente, 3));
static_assert(comprobar(Caso::justo_ochenta, Decision::recomendar, Motivo::cumple, 0));
static_assert(comprobar(Caso::sin_referencia, Decision::abstenerse, Motivo::datos_insuficientes, 3));
static_assert(comprobar(Caso::muestra_cero, Decision::abstenerse, Motivo::datos_insuficientes, 3));
static_assert(comprobar(Caso::sin_mascaras, Decision::abstenerse, Motivo::datos_insuficientes, 3));
static_assert(comprobar(Caso::frontera_fps, Decision::descartar, Motivo::objetivo_incumplido, 3));
static_assert(comprobar(Caso::tiron, Decision::descartar, Motivo::pausa_nueva, 3));

int main() {
    return simular(Caso::mejora).decision == Decision::recomendar ? 0 : 1;
}
