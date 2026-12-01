from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from functools import wraps
from typing import ClassVar

TIEMPO_PREGUNTA = 30
PUNTOS_MAXIMOS = 100


def validar_comodin(func):
    @wraps(func)
    def wrapper(self, nombre: str, *args, **kwargs):
        if not self.tiene_comodin(nombre):
            raise RuntimeError(f"El comodin {nombre} ya fue usado en esta partida")
        return func(self, nombre, *args, **kwargs)
    return wrapper


class Participante(ABC):
    @abstractmethod
    def registrar_acierto(self, puntos: int = PUNTOS_MAXIMOS, tiempo_respuesta: float | None = None) -> int:
        pass

    @abstractmethod
    def tiene_comodin(self, nombre: str) -> bool:
        pass

    @abstractmethod
    def registrar_uso_comodin(self, nombre: str) -> None:
        pass

    @abstractmethod
    def reiniciar_comodines(self) -> None:
        pass


@dataclass
class Jugador(Participante):
    COMODINES: ClassVar[frozenset[str]] = frozenset({"50_50", "saltar"})

    nombre: str
    puntaje: int = 0
    aciertos: int = 0
    tiempo: int = TIEMPO_PREGUNTA
    _comodines_usados: set[str] = field(default_factory=set, init=False)

    def __post_init__(self):
        if not isinstance(self.nombre, str):
            raise TypeError("El nombre debe ser una cadena de texto")
        self.nombre = self.nombre.strip() or "Jugador"
        if (not isinstance(self.tiempo, int) or isinstance(self.tiempo, bool) or self.tiempo <= 0):
            raise ValueError("El tiempo por pregunta debe ser un numero entero positivo")
            
    def registrar_acierto(self, puntos=PUNTOS_MAXIMOS, tiempo_respuesta=None):
        if tiempo_respuesta is not None:
            if puntos <= 0:
                raise ValueError("Los puntos maximos deben ser mayores que cero")
            if tiempo_respuesta < 0 :
                raise ValueError("El tiempo de respuesta no puede ser negativo")
            if tiempo_respuesta >= self.tiempo:
                return 0  # no suma nada

            tiempo_restante = self.tiempo - tiempo_respuesta
            puntos = round(puntos * (tiempo_restante / self.tiempo))

        if puntos <= 0:
            raise ValueError("Los puntos por acierto deben ser mayores que cero")

        self.puntaje += puntos
        self.aciertos += 1
        return puntos

    def tiene_comodin(self, nombre: str) -> bool:
        if nombre not in self.COMODINES:
            raise ValueError(f"El comodin '{nombre}' indicado no existe")
        return nombre not in self._comodines_usados

    @validar_comodin
    def registrar_uso_comodin(self, nombre: str):
        # La validación ya se ejecutó en el decorador; el método solo actualiza el estado
        self._comodines_usados.add(nombre)

    def reiniciar_comodines(self):
        self._comodines_usados.clear()


if __name__ == "__main__":
    jugador = Jugador(" Tomas ")
    assert isinstance(jugador, Participante)
    assert jugador.nombre == "Tomas"
    assert jugador.tiempo == TIEMPO_PREGUNTA
    assert jugador.puntaje == 0 and jugador.aciertos == 0

    jugador.registrar_acierto(10)
    assert jugador.puntaje == 10 and jugador.aciertos == 1

    assert jugador.tiene_comodin("50_50")
    jugador.registrar_uso_comodin("50_50")
    assert not jugador.tiene_comodin("50_50")
    assert jugador.tiene_comodin("saltar")
    jugador.registrar_uso_comodin("saltar")

    try:
        assert jugador.tiene_comodin("saltaron")
    except ValueError as error:
        print(f"Uso inexistente controlado de valor: {error}")

    try:
        jugador.registrar_uso_comodin("50_50")
    except RuntimeError as error:
        print(f"Uso repetido controlado: {error}")

    try:
        jugador.registrar_uso_comodin("saltar")
    except RuntimeError as error:
        print(f"Uso repetido controlado: {error}")

    jugador.reiniciar_comodines()
    assert jugador.tiene_comodin("50_50")
    print(f"Prueba completada: {jugador.nombre}, {jugador.puntaje} puntos y {jugador.aciertos} acierto(s)")
    # Prueba completada: Tomas, 10 puntos y 1 acierto(s)
