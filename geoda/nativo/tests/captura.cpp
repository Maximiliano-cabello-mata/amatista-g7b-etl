#include "geoda/captura.hpp"

using namespace geoda;

// Los tiempos provienen de un recorrido sintético en microsegundos.
constexpr Ventana recorrer(CapturaVista& captura, unsigned contexto, Us tiempo) {
    EnteroAncho marca = 5'000'000'000ULL;
    captura.registrar(marca, contexto, true);
    for (unsigned i = 0; i < cuadros; ++i) {
        marca += tiempo;
        captura.registrar(marca, contexto, true);
    }
    return captura.ventana();
}

constexpr bool captura_continua() {
    CapturaVista c;
    if (c.registrar(0, 1, true) != EstadoCaptura::inicio) return false;
    for (unsigned i = 1; i < cuadros; ++i)
        if (c.registrar(30'000ULL * i, 1, true) != EstadoCaptura::en_curso) return false;
    if (c.registrar(30'000ULL * cuadros, 1, true) != EstadoCaptura::completa) return false;
    if (c.registrar(90'000ULL * cuadros, 1, true) != EstadoCaptura::completa) return false;
    return c.ventana().cantidad == cuadros && p95(c.ventana()) == 30'000 &&
           peor_intervalo(c.ventana()) == 30'000;
}

constexpr bool interrupciones() {
    CapturaVista c;
    c.registrar(0, 1, true);
    c.registrar(15, 1, true);
    if (c.registrar(30, 2, true) != EstadoCaptura::inicio || c.ventana().cantidad) return false;
    c.registrar(45, 2, true);
    if (c.registrar(60, 2, false) != EstadoCaptura::en_reposo || c.ventana().cantidad) return false;
    if (c.registrar(10'000'000, 2, true) != EstadoCaptura::inicio) return false;
    c.registrar(10'000'010, 2, true);
    if (c.ventana().cantidad != 1 || c.ventana().intervalos[0] != 10) return false;
    if (c.registrar(10'000'010, 2, true) != EstadoCaptura::reloj_invalido || c.ventana().cantidad) return false;
    c.registrar(100, 2, true);
    if (c.registrar(99, 2, true) != EstadoCaptura::reloj_invalido) return false;
    c.registrar(0, 2, true);
    if (c.registrar(4'294'967'295ULL, 2, true) != EstadoCaptura::en_curso) return false;
    return c.registrar(8'589'934'591ULL, 2, true) == EstadoCaptura::reloj_invalido &&
           c.ventana().cantidad == 0;
}

constexpr bool experimento_completo() {
    Experimento e{};
    CapturaVista captura;
    const Mascara rueda{90, 10, 10};
    e.accion_compatible_y_permitida = true;
    unsigned contexto = 0;
    for (auto& bloque : e.bloques) {
        bloque.original = recorrer(captura, ++contexto, 40'000);
        bloque.ensayo = recorrer(captura, ++contexto, 32'400);
        bloque.restaurada = recorrer(captura, ++contexto, 40'000);
        bloque.calidad = {&rueda, 1, true};
        bloque.comparable = true;
    }
    if (evaluar(e).decision != Decision::recomendar) return false;
    e.bloques[2].ensayo.intervalos[119] = 180'000;
    const Resultado r = evaluar(e);
    return r.decision == Decision::descartar && r.motivo == Motivo::pausa_nueva && r.bloque == 3;
}

static_assert(captura_continua(), "La ventana debe conservar 120 intervalos");
static_assert(interrupciones(), "El reloj y el contexto delimitan la ventana");
static_assert(experimento_completo(), "Tres fases por bloque desde las marcas sinteticas de captura");

int main() {
    if (!captura_continua()) return 1;
    if (!interrupciones()) return 2;
    if (!experimento_completo()) return 3;
    return 0;
}
