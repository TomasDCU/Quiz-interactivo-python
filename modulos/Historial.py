from __future__ import annotations
from pathlib import Path
import pandas as pd
from modulos.Jugador import Jugador

def guardar_partida(jugador: Jugador,ruta_csv: Path | None = None) -> None:
    if ruta_csv is None:
        carpeta_proyecto = Path(__file__).resolve().parents[1]
        ruta_csv = carpeta_proyecto / "partidas.csv"

    datos_partida = {
        "Nombre": jugador.nombre,
        "Puntaje": jugador.puntaje,
        "Aciertos": jugador.aciertos,
        "Tiempo por pregunta maximo de la sesión [segundos]": jugador.tiempo,
        "Comodin (50:50)": (
            "Usado"
            if not jugador.tiene_comodin("50_50")
            else "No usado"
        ),
        "Comodin (Pasar pregunta)": (
            "Usado"
            if not jugador.tiene_comodin("saltar")
            else "No usado"
        ),
    }

    df_nuevo = pd.DataFrame([datos_partida])

    try:
        archivo_existe = ruta_csv.exists()
        df_nuevo.to_csv(
            ruta_csv,
            mode="a",
            index=False,
            header=not archivo_existe,
            encoding="utf-8-sig"
        )
    except Exception as error:
        print(f"Error al guardar partida: {error}")