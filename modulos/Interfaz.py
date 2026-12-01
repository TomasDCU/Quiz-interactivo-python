from __future__ import annotations
from collections import deque
import html
import queue
import random
import re
import threading
import tkinter as tk
from dataclasses import dataclass
from time import monotonic
import customtkinter as ctk
from modulos.Jugador import Jugador
from modulos.Historial import guardar_partida
from modulos.Pregunta import Pregunta as BancoPreguntasAPI
from pathlib import Path
import pandas as pd

CATEGORIAS: dict[str, int] = {
    "Conocimientos generales": 9,
    "Libros": 10,
    "Películas": 11,
    "Música": 12,
    "Musicales y teatro": 13,
    "Televisión": 14,
    "Videojuegos": 15,
    "Juegos de mesa": 16,
    "Ciencia y naturaleza": 17,
    "Computación": 18,
    "Matemática": 19,
    "Mitología": 20,
    "Deportes": 21,
    "Geografía": 22,
    "Historia": 23,
    "Política": 24,
    "Arte": 25,
    "Celebridades": 26,
    "Animales": 27,
    "Vehículos": 28,
    "Comics": 29,
    "Dispositivos": 30,
    "Anime y manga": 31,
    "Dibujos animados": 32,
}
DIFICULTADES = {"Fácil": "easy", "Media": "medium", "Difícil": "hard"}
OPCION_ALEATORIA = "Al azar"
CANTIDAD_PREGUNTAS = 10
# Dejamos hasta cuatro preguntas listas para que no tengas que esperar entre una y otra
PREGUNTAS_PARA_PRECARGAR = CANTIDAD_PREGUNTAS-3
INTERVALO_TRIVIA_SEGUNDOS = 5.0 #Se setea la espera maxima del request

#Se agrega por error en texto mostrado en algunas preguntas
def _limpiar_texto(texto: str) -> str:
    texto = html.unescape(texto)
    texto = re.sub(r"<[^>]*>", "", texto)
    return texto.strip().rstrip(".")

#Se usa dataclass para crear una clase en forma rapida, evitando escribir métodos __init__ y __repr__ manualmente
#El frozen es para hacer la dataclass inmutable, evitando que sus atributos sean modificados después de la creación
@dataclass(frozen=True)
class PreguntaVista:
    numero: int
    categoria: str
    dificultad: str
    enunciado: str
    correcta: str
    opciones: tuple[str, ...]

@dataclass(frozen=True)
class ResultadoCarga:
    partida_id: int
    numero: int
    pregunta: PreguntaVista | None = None
    error: str | None = None

class InterfazQuiz(ctk.CTk):
    # Ventana con pantalla inicial, precarga en segundo plano y quiz visual

    def __init__(self) -> None:
        super().__init__()
        self.title("Quiz Interactivo Python")
        print(f'El ancho del monitor es de: {self.winfo_screenwidth()} pixeles')
        print(f'El alto del monitor es de:  {self.winfo_screenheight()} pixeles')
        ancho = self.winfo_screenwidth()-15
        alto = self.winfo_screenheight()-65
        self.geometry(f"{ancho}x{alto}+0+0")
        self.configure(fg_color="#0b1220")
        
        self._cola: queue.Queue[ResultadoCarga] = queue.Queue()
        self._lock_consultas = threading.Lock()
        # _ultima_consulta_trivia es un flotante inicializado en None hasta que empieza el juego
        self._ultima_consulta_trivia: float | None = None
        self._cancelacion = threading.Event()
        self._partida_id = 0
        self._jugador: Jugador | None = None
        self._pregunta_actual: PreguntaVista | None = None
        # Acá guardamos las próximas preguntas que ya están cargadas
        self._preguntas_pendientes: deque[PreguntaVista] = deque()
        self._categoria_aleatoria = False
        self._dificultad_aleatoria = False
        self._ultima_categoria_aleatoria: str | None = None
        self._ultima_dificultad_aleatoria: str | None = None
        self._preguntas_obtenidas = 0
        self._preguntas_completadas = 0
        self._cargando = False
        self._error_siguiente: str | None = None
        self._respondida = False
        self._opciones: list[str] = []
        self._botones_opciones: list[ctk.CTkButton] = []
        self._temporizador_id: str | None = None
        self._limite_respuesta: float | None = None
        self._partida_guardada = False

        self._crear_interfaz()
        self.protocol("WM_DELETE_WINDOW", self._cerrar)
        self.after(100, self._procesar_cola)

    def _crear_interfaz(self) -> None:
        contenedor = ctk.CTkFrame(self, fg_color="transparent")
        contenedor.pack(fill="both", expand=True)
        ctk.CTkLabel(
            contenedor,
            text="Quiz interactivo python",
            anchor="center",
            font=ctk.CTkFont(size=30, weight="bold"),
        ).pack(fill="x")
        ctk.CTkLabel(
            contenedor,
            text="Preguntas para poner a prueba lo que sabés",
            anchor="center",
            text_color="#94a3b8",
            font=ctk.CTkFont(size=13),
        ).pack(fill="x", pady=(2, 20))

        self.pantalla_inicio = ctk.CTkFrame(
            contenedor,
            corner_radius=18,
            fg_color="#111c2f",
            border_width=1,
            border_color="#243247",
        )
        self.pantalla_inicio.pack(fill="both", expand=True)
        ctk.CTkLabel(
            self.pantalla_inicio,
            text="Armá tu partida",
            font=ctk.CTkFont(size=23, weight="bold"),
        ).pack(anchor="w", padx=30, pady=(30, 8))
        ctk.CTkLabel(
            self.pantalla_inicio,
            text="Elegí tu nombre, una categoría y una dificultad, y arrancá",
            text_color="#94a3b8",
            wraplength=700,
            justify="left",
        ).pack(anchor="w", padx=30, pady=(0, 24))

        self.pantalla_historial = ctk.CTkFrame(
            contenedor,
            corner_radius=18,
            fg_color="#0b1220"
        )

        formulario = ctk.CTkFrame(self.pantalla_inicio, fg_color="transparent")
        formulario.pack(fill="x", padx=30)
        ctk.CTkLabel(formulario, text="Nombre").grid(row=0, column=0, sticky="w", padx=(0, 16), pady=9)
        self.nombre_var = tk.StringVar()
        self.nombre_entry = ctk.CTkEntry(
            formulario,
            textvariable=self.nombre_var,
            placeholder_text="Tu nombre",
            height=40,
        )
        self.nombre_entry.grid(row=0, column=1, sticky="ew", pady=8)

        ctk.CTkLabel(formulario, text="Categoría").grid(row=1, column=0, sticky="w", padx=(0, 16), pady=9)
        self.categoria_var = tk.StringVar(value=next(iter(CATEGORIAS)))
        self.categoria_combo = ctk.CTkComboBox(
            formulario,
            variable=self.categoria_var,
            values=(OPCION_ALEATORIA, *CATEGORIAS),
            state="readonly",
            height=40,
        )
        self.categoria_combo.grid(row=1, column=1, sticky="ew", pady=8)

        ctk.CTkLabel(formulario, text="Dificultad").grid(row=2, column=0, sticky="w", padx=(0, 16), pady=9)
        self.dificultad_var = tk.StringVar(value="Media")
        self.dificultad_combo = ctk.CTkComboBox(
            formulario,
            variable=self.dificultad_var,
            values=(OPCION_ALEATORIA, *DIFICULTADES),
            state="readonly",
            height=40,
        )
        self.dificultad_combo.grid(row=2, column=1, sticky="ew", pady=8)
        formulario.columnconfigure(1, weight=1)

        self.progreso_inicio = ctk.CTkProgressBar(self.pantalla_inicio, height=10)
        self.progreso_inicio.pack(fill="x", padx=30, pady=(28, 8))
        self.progreso_inicio.set(0)
        self.estado_inicio_var = tk.StringVar(value="Cuando quieras, arrancá la partida")
        ctk.CTkLabel(
            self.pantalla_inicio,
            textvariable=self.estado_inicio_var,
            text_color="#94a3b8",
            wraplength=700,
            justify="left",
        ).pack(anchor="w", padx=30, pady=(0, 14))
        self.boton_inicio = ctk.CTkButton(
            self.pantalla_inicio,
            text="Empezar",
            height=42,
            command=self._comenzar,
        )
        self.boton_inicio.pack(anchor="w", padx=30, pady=(0, 30))

        self.boton_historial = ctk.CTkButton(
        self.pantalla_inicio,
        text="Ver historial",
        height=42,
        fg_color="#475569",
        hover_color="#334155",
        command=self._mostrar_historial
        )

        self.boton_historial.pack(
            anchor="w",
            padx=30,
            pady=(0, 30)
        )

        self.pantalla_juego = ctk.CTkFrame(
            contenedor,
            corner_radius=18,
            fg_color="#111c2f",
            border_width=1,
            border_color="#243247",
        )
        cabecera = ctk.CTkFrame(self.pantalla_juego, fg_color="transparent")
        cabecera.pack(fill="x", padx=28, pady=(26, 0))
        self.progreso_var = tk.StringVar(value="Pregunta 0 de 10")
        ctk.CTkLabel(cabecera, textvariable=self.progreso_var, text_color="#94a3b8").pack(side="left")
        self.puntaje_var = tk.StringVar(value="Puntaje: 0")
        ctk.CTkLabel(
            cabecera,
            textvariable=self.puntaje_var,
            text_color="#93c5fd",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(side="right")

        self.progreso_juego = ctk.CTkProgressBar(self.pantalla_juego, height=9)
        self.progreso_juego.pack(fill="x", padx=28, pady=(18, 18))
        self.progreso_juego.set(0)
        self.categoria_juego_var = tk.StringVar()
        ctk.CTkLabel(
            self.pantalla_juego,
            textvariable=self.categoria_juego_var,
            text_color="#60a5fa",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(anchor="w", padx=28)
        self.temporizador_var = tk.StringVar()
        ctk.CTkLabel(
            self.pantalla_juego,
            textvariable=self.temporizador_var,
            text_color="#93c5fd",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="e", padx=28, pady=(4, 8))
        self.enunciado_var = tk.StringVar(value="")
        ctk.CTkLabel(
            self.pantalla_juego,
            textvariable=self.enunciado_var,
            wraplength=700,
            justify="left",
            anchor="w",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#f8fafc",
        ).pack(fill="x", anchor="w", padx=28, pady=(6, 20))

        self.opciones_frame = ctk.CTkFrame(self.pantalla_juego, fg_color="transparent")
        self.opciones_frame.pack(fill="x", padx=28)
        self.mensaje_var = tk.StringVar(value="")
        ctk.CTkLabel(
            self.pantalla_juego,
            textvariable=self.mensaje_var,
            wraplength=700,
            justify="left",
            text_color="#cbd5e1",
        ).pack(fill="x", anchor="w", padx=28, pady=(14, 8))

        acciones = ctk.CTkFrame(self.pantalla_juego, fg_color="transparent")
        acciones.pack(fill="x", padx=28, pady=(8, 24))
        self.boton_5050 = ctk.CTkButton(
            acciones,
            text="Comodín 50:50",
            height=40,
            command=self._usar_5050,
        )
        self.boton_5050.pack(side="left", padx=(0, 8))
        self.boton_saltar = ctk.CTkButton(
            acciones,
            text="Pasar pregunta",
            height=40,
            command=self._saltar,
            fg_color="#263b5b",
            hover_color="#334e75",
        )
        self.boton_saltar.pack(side="left")
        self.boton_siguiente = ctk.CTkButton(
            acciones,
            text="Próxima pregunta",
            height=40,
            state="disabled",
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            command=self._siguiente,
        )
        self.boton_siguiente.pack(side="right")
        self.boton_cerrar = ctk.CTkButton(
            contenedor,
            text="Cerrar",
            height=38,
            fg_color="#b81616",
            hover_color="#dd1111",
            command=self._cerrar,
        )
        self.boton_cerrar.pack(anchor="e", padx=28, pady=(0, 14))

    def _mostrar_historial(self) -> None:
        carpeta_proyecto = Path(__file__).resolve().parents[1]
        ruta_csv = carpeta_proyecto / "partidas.csv"

        try:
            df_partidas = pd.read_csv(ruta_csv,encoding="utf-8-sig")
        except Exception as error:
            self.estado_inicio_var.set(
                f"No se pudo cargar el historial: {error}"
            )
            return

        self.pantalla_inicio.pack_forget()
        self.pantalla_juego.pack_forget()

        for widget in self.pantalla_historial.winfo_children():
            widget.destroy()

        self.pantalla_historial.pack(fill="both", expand=True)

        card = ctk.CTkFrame(
            self.pantalla_historial,
            width=900,
            corner_radius=15,
            fg_color="#111c2f",
            border_width=1,
            border_color="#243247"
        )

        card.pack(
            padx=50,
            pady=50,
            fill="both",
            expand=False
        )

        ctk.CTkLabel(
            card,
            text="📊 Historial de Partidas",
            font=ctk.CTkFont(size=28, weight="bold")
        ).pack(pady=(20, 25))

        if not df_partidas.empty:
            mejor = df_partidas.iloc[0]
            ctk.CTkLabel(
                card,
                text=f"🏆 Mejor partida: {mejor['Nombre']} ({mejor['Puntaje']} pts)",
                text_color="#facc15",
                font=ctk.CTkFont(size=18, weight="bold")
            ).pack(pady=(0, 20))

        cabecera = ctk.CTkFrame(card, fg_color="#172338")
        cabecera.pack(fill="x", padx=20)
        ctk.CTkLabel(cabecera, text="#", width=50).pack(side="left")
        ctk.CTkLabel(cabecera, text="Jugador", width=250).pack(side="left")
        ctk.CTkLabel(cabecera, text="Puntaje", width=150).pack(side="left")
        ctk.CTkLabel(cabecera, text="Aciertos", width=150).pack(side="left")

        if df_partidas.empty:
            contenido = "No hay partidas guardadas aún."
        else:
            contenido = ""

            df_partidas = df_partidas.sort_values(
                by="Puntaje",
                ascending=False
            )

            for posicion, (_, fila) in enumerate(df_partidas.iterrows(), start=1):
                fila_frame = ctk.CTkFrame(
                    card,
                    fg_color="#0f172a"
                )

                fila_frame.pack(
                    fill="x",
                    padx=20,
                    pady=2
                )

                ctk.CTkLabel(
                    fila_frame,
                    text=str(posicion),
                    width=50
                ).pack(side="left")

                ctk.CTkLabel(
                    fila_frame,
                    text=fila["Nombre"],
                    width=250
                ).pack(side="left")

                ctk.CTkLabel(
                    fila_frame,
                    text=f'{fila["Puntaje"]} pts',
                    width=150,
                    text_color="#60a5fa"
                ).pack(side="left")

                ctk.CTkLabel(
                    fila_frame,
                    text=f'{fila["Aciertos"]}/10',
                    width=150,
                    text_color="#4ade80"
                ).pack(side="left")

        label_historial = ctk.CTkLabel(
            self.pantalla_historial,
            text=contenido,
            justify="left",
            anchor="w",
            wraplength=900
        )

        label_historial.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=20
        )

        ctk.CTkButton(
            self.pantalla_historial,
            text="Volver",
            command=lambda: (
                self.pantalla_historial.pack_forget(),
                self.pantalla_inicio.pack(fill="both", expand=True)
            )
        ).pack(pady=(0, 20))

    def _comenzar(self) -> None:
        if self._cargando:
            return
        nombre = self.nombre_var.get().strip() or "Jugador"
        categoria_elegida = self.categoria_var.get()
        dificultad_elegida = self.dificultad_var.get()
        categoria_aleatoria = categoria_elegida == OPCION_ALEATORIA
        dificultad_aleatoria = dificultad_elegida == OPCION_ALEATORIA
        categoria_id = None if categoria_aleatoria else CATEGORIAS.get(categoria_elegida)
        dificultad = None if dificultad_aleatoria else DIFICULTADES.get(dificultad_elegida)
        if (not categoria_aleatoria and categoria_id is None) or (
            not dificultad_aleatoria and dificultad is None
        ):
            self.estado_inicio_var.set("Elegí una categoría y una dificultad válidas")
            return

        self._cancelar_partida_actual()
        self._partida_id += 1
        self._cancelacion = threading.Event()
        self._jugador = Jugador(nombre)
        self._partida_guardada = False
        self._categoria_id = categoria_id
        self._dificultad = dificultad
        self._categoria_aleatoria = categoria_aleatoria
        self._dificultad_aleatoria = dificultad_aleatoria
        self._ultima_categoria_aleatoria = None
        self._ultima_dificultad_aleatoria = None
        self._preguntas_obtenidas = 0
        self._preguntas_completadas = 0
        self._pregunta_actual = None
        self._preguntas_pendientes.clear()
        self._pregunta_respondida = False
        self._error_siguiente = None
        self._opciones = []
        self._cargando = False
        self._mostrar_pantalla_inicio()
        self.progreso_inicio.set(0)
        self.estado_inicio_var.set("Buscando y traduciendo la primera pregunta")
        self.boton_inicio.configure(
            state="disabled",
            text="Buscando primera pregunta",
            command=self._comenzar,
        )
        self._solicitar_pregunta()

    def _cancelar_partida_actual(self) -> None:
        anterior = getattr(self, "_cancelacion", None)
        if anterior is not None:
            anterior.set()
        self._cancelar_temporizador()
        self._cargando = False

    def _solicitar_pregunta(self) -> None:
        if (
            self._cargando
            or self._preguntas_obtenidas >= CANTIDAD_PREGUNTAS
            or len(self._preguntas_pendientes) >= PREGUNTAS_PARA_PRECARGAR
        ):
            return
        self._cargando = True
        partida_id = self._partida_id
        numero = self._preguntas_obtenidas + 1
        cancelacion = self._cancelacion
        categoria_id = self._categoria_id
        dificultad = self._dificultad
        if self._categoria_aleatoria:
            categorias_disponibles = [
                (nombre, identificador)
                for nombre, identificador in CATEGORIAS.items()
                if nombre != self._ultima_categoria_aleatoria
            ]
            categoria_nombre, categoria_id = random.choice(categorias_disponibles)
            self._ultima_categoria_aleatoria = categoria_nombre
        if self._dificultad_aleatoria:
            dificultades_disponibles = [
                (nombre, valor)
                for nombre, valor in DIFICULTADES.items()
                if nombre != self._ultima_dificultad_aleatoria
            ]
            dificultad_nombre, dificultad = random.choice(dificultades_disponibles)
            self._ultima_dificultad_aleatoria = dificultad_nombre
        self._error_siguiente = None
        self._actualizar_estado_carga()
        hilo = threading.Thread(
            target=self._cargar_pregunta,
            args=(partida_id, numero, categoria_id, dificultad, cancelacion),
            daemon=True,
            name=f"carga-pregunta-{numero}",
        )
        hilo.start()

    def _cargar_pregunta(
        self,
        partida_id: int,
        numero: int,
        categoria_id: int,
        dificultad: str,
        cancelacion: threading.Event,
    ) -> None:
        try:
            with self._lock_consultas:
                if cancelacion.is_set():
                    return
                if self._ultima_consulta_trivia is not None:
                    espera = INTERVALO_TRIVIA_SEGUNDOS - (monotonic() - self._ultima_consulta_trivia)
                    if espera > 0 and cancelacion.wait(espera):
                        return
                if cancelacion.is_set():
                    return
                self._ultima_consulta_trivia = monotonic()
                proveedor = BancoPreguntasAPI(categoria_id)
                filas = proveedor.devolver_pregunta(1, dificultad)

            if cancelacion.is_set():
                return
            if not filas:
                raise RuntimeError("No encontramos preguntas para esa categoría y dificultad")

            fila = filas[0]
            if not isinstance(fila, (list, tuple)) or len(fila) < 6:
                raise ValueError("La respuesta llegó con un formato inesperado")
            categoria, enunciado, correcta, *incorrectas = fila[:6]
            opciones = list(incorrectas[:3]) + [correcta]
            if not all(isinstance(opcion, str) and opcion.strip() for opcion in opciones):
                raise ValueError("La pregunta llegó sin todas las opciones")
            random.shuffle(opciones)
            pregunta = PreguntaVista(
                numero=numero,
                categoria=_limpiar_texto(str(categoria)),
                dificultad=next(
                    (nombre for nombre, valor in DIFICULTADES.items() if valor == dificultad),
                    dificultad,
                ),
                enunciado=_limpiar_texto(str(enunciado)),
                correcta=_limpiar_texto(str(correcta)),
                opciones=tuple(_limpiar_texto(opcion) for opcion in opciones),
            )
            self._cola.put(ResultadoCarga(partida_id=partida_id, numero=numero, pregunta=pregunta))
        except Exception as error:
            if not cancelacion.is_set():
                self._cola.put(
                    ResultadoCarga(
                        partida_id=partida_id,
                        numero=numero,
                        error=str(error).replace(".", ""),
                    )
                )

    def _procesar_cola(self) -> None:
        while True:
            try:
                resultado = self._cola.get_nowait()
            except queue.Empty:
                break

            if resultado.partida_id != self._partida_id or self._cancelacion.is_set():
                continue
            self._cargando = False
            if resultado.error:
                self._error_siguiente = resultado.error
                if self._pregunta_actual is None:
                    self._mostrar_pantalla_inicio()
                    self.estado_inicio_var.set(
                        f"No pudimos cargar la pregunta {resultado.numero}\n{resultado.error}"
                    )
                    self.boton_inicio.configure(state="normal", text="Volver a intentar")
                self._actualizar_estado_carga()
                continue

            if resultado.pregunta is None:
                continue
            self._preguntas_obtenidas += 1
            self.progreso_inicio.set(self._preguntas_obtenidas / CANTIDAD_PREGUNTAS)
            if self._pregunta_actual is None:
                self._pregunta_actual = resultado.pregunta
                self._mostrar_pantalla_juego()
                self._mostrar_pregunta()
            else:
                self._preguntas_pendientes.append(resultado.pregunta)
            self._actualizar_estado_carga()
            self._solicitar_pregunta()

        self.after(100, self._procesar_cola)

    def _mostrar_pantalla_inicio(self) -> None:
        self.pantalla_juego.pack_forget()
        self.pantalla_inicio.pack(fill="both", expand=True)

    def _mostrar_pantalla_juego(self) -> None:
        self.pantalla_inicio.pack_forget()
        self.pantalla_juego.pack(fill="both", expand=True)

    def _mostrar_pregunta(self) -> None:
        self._cancelar_temporizador()
        pregunta = self._pregunta_actual
        if pregunta is None:
            return
        self._pregunta_respondida = False
        self.progreso_var.set(f"Pregunta {pregunta.numero} de {CANTIDAD_PREGUNTAS}")
        self.progreso_juego.set(self._preguntas_completadas / CANTIDAD_PREGUNTAS)
        self.puntaje_var.set(f"Puntaje: {self._jugador.puntaje if self._jugador else 0}")
        self.categoria_juego_var.set(
            f"Categoría {pregunta.categoria.title()}, Dificultad {pregunta.dificultad.title()}"
        )
        self.enunciado_var.set(pregunta.enunciado)
        self.mensaje_var.set("Elegí una respuesta")
        self._limpiar_opciones()
        self._opciones = list(pregunta.opciones)
        for indice, opcion in enumerate(self._opciones):
            boton = ctk.CTkButton(
                self.opciones_frame,
                text=opcion,
                height=46,
                anchor="w",
                fg_color="#172338",
                hover_color="#263b5b",
                text_color="#f8fafc",
                border_width=1,
                border_color="#334155",
                command=lambda indice=indice: self._responder(indice),
            )
            boton.pack(fill="x", pady=5)
            self._botones_opciones.append(boton)

        # El boton se encuentra habilitado si el jugador tiene el comodín
        # En caso contrario, el boton se encuentra deshabilitado
        # La interfaz muestra con distinta apariencia si el boton está habilitado o deshabilitado
        self.boton_5050.configure(
            state="normal" if self._jugador and self._jugador.tiene_comodin("50_50") else "disabled"
        )
        self.boton_saltar.configure(
            state="normal" if self._jugador and self._jugador.tiene_comodin("saltar") else "disabled"
        )
        self.boton_siguiente.configure(state="disabled", text="Próxima pregunta")
        self._iniciar_temporizador()

    def _iniciar_temporizador(self) -> None:
        if self._jugador is None or self._pregunta_actual is None:
            return
        self._limite_respuesta = monotonic() + self._jugador.tiempo
        self._actualizar_temporizador()

    def _actualizar_temporizador(self) -> None:
        self._temporizador_id = None
        if self._limite_respuesta is None or self._pregunta_respondida:
            return
        restante = self._limite_respuesta - monotonic()
        if restante <= 0:
            self._completar_pregunta("Se te terminó el tiempo", revelar_respuesta=True)
            return
        self.temporizador_var.set(f"Te quedan {int(restante + 0.999)} s") # Se suma 0.999 para hacer redondeo hacia arriba
        self._temporizador_id = self.after(100, self._actualizar_temporizador)

    def _cancelar_temporizador(self) -> None:
        self._limite_respuesta = None
        if self._temporizador_id is not None:
            try:
                self.after_cancel(self._temporizador_id)
            except tk.TclError:
                pass
            self._temporizador_id = None
        if hasattr(self, "temporizador_var"):
            self.temporizador_var.set("")

    def _tiempo_vencido(self) -> bool:
        return self._limite_respuesta is not None and monotonic() >= self._limite_respuesta

    def _responder(self, indice: int) -> None:
        if self._pregunta_respondida or self._jugador is None or self._pregunta_actual is None:
            return
        if self._tiempo_vencido():
            self._completar_pregunta("Se te terminó el tiempo", revelar_respuesta=True)
            return

        correcta = self._opciones[indice] == self._pregunta_actual.correcta
        if correcta:
            restante = max(0.0, self._limite_respuesta - monotonic())
            tiempo_respuesta = self._jugador.tiempo - restante
            puntos = self._jugador.registrar_acierto(tiempo_respuesta=tiempo_respuesta)
            mensaje = f"¡Bien! Sumaste {puntos} puntos"
        else:
            mensaje = f"No era esa, la respuesta correcta era: {self._pregunta_actual.correcta}"
        self._completar_pregunta(
            mensaje,
            revelar_respuesta=True,
            correcta=correcta,
            indice_elegido=indice,
        )

    def _completar_pregunta(
        self,
        mensaje: str,
        *,
        revelar_respuesta: bool,
        correcta: bool = False,
        indice_elegido: int | None = None,
    ) -> None:
        if self._pregunta_respondida:
            return
        self._pregunta_respondida = True
        self._preguntas_completadas += 1
        self._cancelar_temporizador()
        self.puntaje_var.set(f"Puntaje: {self._jugador.puntaje if self._jugador else 0}")
        self.mensaje_var.set(mensaje)

        for indice, boton in enumerate(self._botones_opciones):
            boton.configure(state="disabled")
            if revelar_respuesta and self._pregunta_actual and self._opciones[indice] == self._pregunta_actual.correcta:
                boton.configure(fg_color="#15803d", hover_color="#166534")
            elif indice == indice_elegido and not correcta:
                boton.configure(fg_color="#b91c1c", hover_color="#991b1b")

        self.boton_5050.configure(state="disabled")
        self.boton_saltar.configure(state="disabled")
        self.progreso_juego.set(self._preguntas_completadas / CANTIDAD_PREGUNTAS)
        self._actualizar_boton_siguiente()

    def _actualizar_boton_siguiente(self) -> None:
        if not self._pregunta_respondida:
            return
        if self._preguntas_completadas >= CANTIDAD_PREGUNTAS:
            self.boton_siguiente.configure(state="normal", text="Ver resultado")
        elif self._preguntas_pendientes:
            self.boton_siguiente.configure(state="normal", text="Próxima pregunta")
        elif self._error_siguiente:
            self.boton_siguiente.configure(state="normal", text="Volver a buscar")
        else:
            self.boton_siguiente.configure(state="disabled", text="Buscando la próxima")

    def _usar_5050(self) -> None:
        if self._pregunta_respondida or self._jugador is None or self._pregunta_actual is None:
            return
        if self._tiempo_vencido():
            self._completar_pregunta("Se agotó el tiempo", revelar_respuesta=True)
            return
        incorrectas = [
            indice for indice, opcion in enumerate(self._opciones)
            if opcion != self._pregunta_actual.correcta
            and str(self._botones_opciones[indice].cget("state")) == "normal"
        ]
        if len(incorrectas) < 2:
            self.mensaje_var.set("No quedan dos opciones incorrectas para usar el 50:50")
            return

        eliminadas = set(random.sample(incorrectas, 2))
        for indice in eliminadas:
            self._botones_opciones[indice].configure(state="disabled")
        self._jugador.registrar_uso_comodin("50_50")
        self.boton_5050.configure(state="disabled")
        self.mensaje_var.set("Usaste el comodín 50:50, el tiempo sigue corriendo")

    def _saltar(self) -> None:
        if self._pregunta_respondida or self._jugador is None:
            return
        if self._tiempo_vencido():
            self._completar_pregunta("Se agotó el tiempo", revelar_respuesta=True)
            return
        self._jugador.registrar_uso_comodin("saltar")
        self._completar_pregunta("Pasaste esta pregunta, no sumás puntos", revelar_respuesta=True)

    def _siguiente(self) -> None:
        if self._preguntas_completadas >= CANTIDAD_PREGUNTAS:
            self._mostrar_resultado()
            return
        if not self._preguntas_pendientes:
            if self._error_siguiente:
                self._solicitar_pregunta()
            return

        self._pregunta_actual = self._preguntas_pendientes.popleft()
        self._error_siguiente = None
        self._mostrar_pregunta()
        self._actualizar_estado_carga()
        self._solicitar_pregunta()

    def _actualizar_estado_carga(self) -> None:
        if self._error_siguiente:
            texto = f"No pudimos cargar más preguntas: {self._error_siguiente}"
        elif self._cargando:
            if self._preguntas_pendientes:
                cantidad = len(self._preguntas_pendientes)
                texto = f"Estamos buscando más preguntas, ya hay {cantidad} cargadas"
            else:
                texto = "Estamos buscando la próxima pregunta"
        elif self._preguntas_pendientes:
            cantidad = len(self._preguntas_pendientes)
            texto = f"Ya hay {cantidad} preguntas cargadas"
        else:
            texto = ""
        if self._pregunta_actual is None:
            self.estado_inicio_var.set(texto or "Estamos buscando una pregunta")
            if self._error_siguiente:
                self.boton_inicio.configure(
                    state="normal", text="Volver a intentar", command=self._comenzar
                )
            elif self._cargando:
                self.boton_inicio.configure(state="disabled", text="Buscando pregunta")
        else:
            self.mensaje_var.set(texto)
            self._actualizar_boton_siguiente()

    def _mostrar_resultado(self) -> None:
        self._cancelar_temporizador()
        self._cancelacion.set()
        self._mostrar_pantalla_inicio()
        estado_guardado = ""
        if not self._partida_guardada and self._jugador is not None:
            self._partida_guardada = True
            try:
                guardar_partida(self._jugador)
                estado_guardado = "\nLa partida se guardó en partidas.csv"
            except Exception:
                estado_guardado = "\nNo se pudo guardar la partida en el historial"
        self.estado_inicio_var.set(
            f"¡Terminaste la partida, {self._jugador.nombre}! "
            f"Sumaste {self._jugador.puntaje} puntos y adivinaste {self._jugador.aciertos} preguntas"
            f"{estado_guardado}"
        )
        self.boton_inicio.configure(text="Jugar de nuevo", state="normal")
        self.progreso_inicio.set(1)

    def _limpiar_opciones(self) -> None:
        for boton in self._botones_opciones:
            boton.destroy()
        self._botones_opciones.clear()

    def _cerrar(self) -> None:
        self._cancelacion.set()
        self._cancelar_temporizador()
        self.destroy()