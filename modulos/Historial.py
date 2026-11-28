from __future__ import annotations
from pathlib import Path
import pandas as pd
from modulos.Jugador import Jugador

def guardar_partida(jugador: Jugador, ruta_csv: Path | None = None) -> None:
    """Agrega al CSV el resultado del jugador y el uso de sus comodines."""
    if ruta_csv is None:
        carpeta_proyecto = Path(__file__).resolve().parents[1]
        ruta_csv = carpeta_proyecto / "partidas.csv"

    partida = pd.DataFrame(
        [{
            "Nombre": jugador.nombre,
            "Puntaje": jugador.puntaje,
            "Aciertos": jugador.aciertos,
            "Tiempo por pregunta maximo de la sesión [segundos]": jugador.tiempo,
            "Comodin (50:50)": "Usado" if not jugador.tiene_comodin("50_50") else "No usado",
            "Comodin (Pasar pregunta)": "Usado" if not jugador.tiene_comodin("saltar") else "No usado",
        }]
    )
    archivo_existente = ruta_csv.exists() and ruta_csv.stat().st_size > 0
    partida.to_csv(
        ruta_csv,
        mode="a",
        index=False,
        header=not archivo_existente,
        encoding="utf-8" if archivo_existente else "utf-8-sig",
    )