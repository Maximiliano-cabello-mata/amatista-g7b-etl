#ifndef GEODA_SIMULACION_SENSIBILIDAD_HPP
#define GEODA_SIMULACION_SENSIBILIDAD_HPP
#include "geoda.hpp"

namespace simulacion {
using namespace geoda;

constexpr Mascara geometria_ok[] = {{90, 10, 10}};
constexpr Mascara geometria_degradada[] = {{75, 25, 25}};
enum class Variante { normal, detalle_perdido, tiron, deriva };

// Tiempos sinteticos de un recorrido. En cada ventana hay 108 cuadros
// al 90%, siete al 100% y cinco al 105% del P95 configurado.
constexpr Ventana recorrido(Us nominal, unsigned fase) {
    Ventana ventana{};
    ventana.cantidad = cuadros;
    for (unsigned i = 0; i < cuadros; ++i) {
        const unsigned posicion = (37 * i + 17 * fase) % cuadros;
        const unsigned factor = posicion < 108 ? 90 : (posicion < 115 ? 100 : 105);
        ventana.intervalos[i] = nominal * factor / 100;
    }
    return ventana;
}

// La fraccion modificable f se expresa en puntos porcentuales, de 0 a 100.
// B = A * (1 - f/2) + 400 us, redondeado al microsegundo mas cercano.
constexpr Us con_ajuste(Us antes, unsigned fraccion_pct) {
    return static_cast<Us>((static_cast<EnteroAncho>(antes) * (200 - fraccion_pct)
                            + 100) / 200 + 400);
}

constexpr Resultado ejecutar(Us nominal, unsigned fraccion_pct,
                             Variante variante = Variante::normal) {
    Experimento experimento{};
    experimento.accion_compatible_y_permitida = true;
    for (unsigned j = 0; j < repeticiones; ++j) {
        auto& bloque = experimento.bloques[j];
        bloque.comparable = true;
        bloque.original = recorrido(nominal, j);
        bloque.ensayo = bloque.original;
        for (auto& intervalo : bloque.ensayo.intervalos)
            intervalo = con_ajuste(intervalo, fraccion_pct);
        const bool deriva = j == 2 && variante == Variante::deriva;
        bloque.restaurada = recorrido(deriva ? nominal * 8 / 10 : nominal, j + 3);
        bloque.calidad = {geometria_ok, 1, true};
        if (j == 2 && variante == Variante::detalle_perdido)
            bloque.calidad = {geometria_degradada, 1, true};
        if (j == 2 && variante == Variante::tiron)
            bloque.ensayo.intervalos[0] = 180000;
    }
    return evaluar(experimento);
}

constexpr Resultado sin_telemetria(bool compatible) {
    Experimento vacio{};
    vacio.accion_compatible_y_permitida = compatible;
    // Aunque se declarara comparable, las ventanas y las máscaras faltan.
    for (auto& bloque : vacio.bloques) bloque.comparable = true;
    return evaluar(vacio);
}
} // namespace simulacion
#endif
