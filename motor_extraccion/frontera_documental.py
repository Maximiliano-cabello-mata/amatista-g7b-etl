# [REVISION 2026-11-27] Frontera determinista de rastreo (amplitud, foco, foco_puentes) con presupuesto de paginas.
"""Selección determinista de la próxima página documental, sin red ni etiquetas de evaluación."""
import re
import unicodedata
from dataclasses import dataclass
from urllib.parse import unquote, urlsplit


def palabras(texto):
    """Conjunto de palabras normalizadas."""
    base = unicodedata.normalize("NFKD", texto.casefold())
    limpio = "".join(letra for letra in base if not unicodedata.combining(letra))
    return set(re.findall(r"[^\W_]+", limpio))


def jaccard(a, b):
    """Indice de Jaccard entre dos conjuntos."""
    union = a | b
    return len(a & b) / len(union) if union else 0.0


# [REVISION-MUERTO] calificar() no se usa en ningun lugar del repo (site.puntuar_enlaces lo reemplazo).
def calificar(url, ancla, encabezado, temas, profundidad):
    """Puntuacion de un enlace por ancla, ruta y encabezado."""
    ruta = palabras(unquote(urlsplit(url).path))
    etiqueta = palabras(ancla)
    senal = (0.60 * jaccard(etiqueta, temas) + 0.25 * jaccard(ruta, temas)
             + 0.15 * jaccard(palabras(encabezado), temas))
    puente = bool((etiqueta | palabras(urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1]))
                  & {"indice", "index", "catalogo", "catalog", "referencia", "reference"})
    return senal * 0.85 ** max(0, profundidad - 1), puente


@dataclass
class Candidato:
    """URL pendiente con su profundidad y prioridad."""
    url: str
    profundidad: int
    orden: int
    puntuacion: float
    puente: bool
    saltos_fuera: int = 0


class Frontera:
    """Cola de URLs pendientes con estrategia de seleccion."""
    estrategias = {"amplitud", "foco", "foco_puentes"}

    def __init__(self, estrategia, presupuesto):
        """Valida estrategia y presupuesto."""
        if estrategia not in self.estrategias or presupuesto < 1:
            raise ValueError("Estrategia desconocida o presupuesto inferior a uno")
        self.estrategia = estrategia
        self.presupuesto = presupuesto
        self.pendientes = {}
        self.visitadas = set()
        self.turnos = 0
        self.orden = 0

    def ofrecer(self, url, profundidad=0, puntuacion=0.0, puente=False, saltos_fuera=0):
        """Agrega o mejora una URL pendiente."""
        if url in self.visitadas:
            return
        anterior = self.pendientes.get(url)
        if anterior is None:
            self.pendientes[url] = Candidato(url, profundidad, self.orden, puntuacion, puente, saltos_fuera)
            self.orden += 1
        else:
            # Mantener los límites de una ruta real cuando dos padres alcanzan la misma URL.
            if ((saltos_fuera, profundidad, -puntuacion)
                    < (anterior.saltos_fuera, anterior.profundidad, -anterior.puntuacion)):
                anterior.saltos_fuera = saltos_fuera
                anterior.profundidad = profundidad
                anterior.puntuacion = puntuacion
            anterior.puente |= puente

    def siguiente(self):
        """Saca la siguiente URL segun la estrategia."""
        if not self.pendientes or len(self.visitadas) >= self.presupuesto:
            return None
        # [REVISION-OPTIMIZAR] min() sobre todos los pendientes en cada llamada (O(N) por pagina); un heap lo haria O(log N).
        candidatos = self.pendientes.values()
        semillas = [c for c in candidatos if c.profundidad == 0]
        por_amplitud = lambda c: (c.profundidad, c.orden)
        if semillas:
            elegido = min(semillas, key=por_amplitud)
        elif self.estrategia == "amplitud":
            elegido = min(candidatos, key=por_amplitud)
        else:
            self.turnos += 1
            puentes = []
            if self.estrategia == "foco_puentes" and self.turnos % 3 == 0:
                puentes = [c for c in candidatos if c.puente]
            if puentes:
                elegido = min(puentes, key=por_amplitud)
            else:
                elegido = min(candidatos, key=lambda c: (-c.puntuacion, c.profundidad, c.orden))
        del self.pendientes[elegido.url]
        self.visitadas.add(elegido.url)
        return elegido
