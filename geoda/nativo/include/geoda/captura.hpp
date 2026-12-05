#ifndef GEODA_CAPTURA_HPP
#define GEODA_CAPTURA_HPP

#include "controlador.hpp"

namespace geoda {

enum class EstadoCaptura { en_reposo, inicio, en_curso, completa, reloj_invalido };

// Una instancia por vista. El adaptador avanza "contexto" al cambiar la escena,
// la tarea, el recorrido, una propiedad del usuario o la fase A, B o A'.
class CapturaVista {
public:
    constexpr EstadoCaptura registrar(EnteroAncho marca_us, EnteroAncho contexto,
                                      bool en_movimiento) {
        if (!en_movimiento) {
            reiniciar();
            return EstadoCaptura::en_reposo;
        }
        if (!iniciada_ || contexto != contexto_) {
            ventana_.cantidad = 0;
            iniciada_ = true;
            contexto_ = contexto;
            anterior_ = marca_us;
            return EstadoCaptura::inicio;
        }
        if (ventana_.cantidad == cuadros) return EstadoCaptura::completa;
        if (marca_us <= anterior_ || marca_us - anterior_ > static_cast<Us>(-1)) {
            reiniciar();
            return EstadoCaptura::reloj_invalido;
        }
        ventana_.intervalos[ventana_.cantidad++] = static_cast<Us>(marca_us - anterior_);
        anterior_ = marca_us;
        return ventana_.cantidad == cuadros ? EstadoCaptura::completa : EstadoCaptura::en_curso;
    }

    constexpr const Ventana& ventana() const { return ventana_; }

    constexpr void reiniciar() {
        ventana_.cantidad = 0;
        iniciada_ = false;
    }

private:
    Ventana ventana_{};
    EnteroAncho anterior_ = 0;
    EnteroAncho contexto_ = 0;
    bool iniciada_ = false;
};
} // namespace geoda
#endif
