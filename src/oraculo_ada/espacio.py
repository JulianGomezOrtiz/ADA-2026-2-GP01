"""Indexación y muestreo del espacio de configuraciones del curso."""

from math import prod
from operator import index


RANURAS = ("rol", "estrategia", "formato", "estilo", "cierre")
CAMPOS = (*RANURAS, "temperatura")


class Espacio:
    """Enumera configuraciones como un odómetro con una base por campo."""

    def __init__(self, n_opciones=(8, 8, 8, 8, 8), temperaturas=(0.0,)):
        n_opciones = tuple(map(index, n_opciones))
        if len(n_opciones) != len(RANURAS) or any(n <= 0 for n in n_opciones):
            raise ValueError("Cada una de las cinco ranuras necesita opciones")
        self._fijar_opciones((*map(range, n_opciones), tuple(temperaturas)))

    def _fijar_opciones(self, opciones):
        self._opciones = opciones
        self._posiciones = {
            campo: {opcion: i for i, opcion in enumerate(valores)}
            for campo, valores in zip(CAMPOS, opciones)
        }
        if any(not valores or len(valores) != len(self._posiciones[campo])
               for campo, valores in zip(CAMPOS, opciones)):
            raise ValueError("Cada campo necesita opciones distintas y al menos una")
        self.tamano = prod(map(len, opciones))

    def config_de_indice(self, i):
        """Devuelve la configuración en la posición i, con temperatura al final."""
        i = index(i)
        if not 0 <= i < self.tamano:
            raise IndexError("Índice de configuración fuera del espacio")
        valores = []
        for opciones in reversed(self._opciones):
            i, digito = divmod(i, len(opciones))
            valores.append(opciones[digito])
        return dict(zip(CAMPOS, reversed(valores)))

    def indice_de_config(self, c):
        """Codifica una configuración completa del espacio en base mixta."""
        if c.keys() != self._posiciones.keys():
            raise ValueError("La configuración debe tener exactamente los seis campos")
        i = 0
        for campo, posiciones in self._posiciones.items():
            try:
                digito = posiciones[c[campo]]
            except KeyError as error:
                raise ValueError(f"Opción fuera del espacio en {campo}") from error
            i = i * len(posiciones) + digito
        return i

    def vecinos(self, c, ranura):
        """Devuelve las configuraciones que cambian solo el campo indicado."""
        self.indice_de_config(c)
        return [dict(c, **{ranura: opcion}) for opcion in self._posiciones[ranura]
                if opcion != c[ranura]]

    def subespacio(self, opciones_por_ranura):
        """Restringe los campos indicados y conserva los valores del catálogo."""
        for campo in opciones_por_ranura:
            if campo not in self._posiciones:
                raise ValueError(f"Campo desconocido: {campo}")
        opciones = tuple(
            tuple(opciones_por_ranura.get(campo, valores))
            for campo, valores in zip(CAMPOS, self._opciones)
        )
        for campo, valores in zip(CAMPOS, opciones):
            if any(valor not in self._posiciones[campo] for valor in valores):
                raise ValueError(f"Opción fuera del espacio en {campo}")
        espacio = Espacio.__new__(Espacio)
        espacio._fijar_opciones(opciones)
        return espacio

    def muestra(self, n, rng):
        """Muestrea sin reemplazo con un generador compatible con random.Random."""
        return [self.config_de_indice(i) for i in rng.sample(range(self.tamano), n)]
