# Quiz Interactivo en Python

Trabajo Práctico Integrador para la materia Laboratorio 2

## Quiz Interactivo Python
Programa de preguntas utilizando una API, con interfaz gráfica y sistema de puntos por tiempo
Son 10 preguntas, cada una con 30 seg para responder

## Instalación y uso:
* Instalación de requerimientos: pip install -r requirements.txt
* Descargar desde:https://github.com/TomasDCU/Quiz-interactivo-python
* Ejecutar el archivo Ejecutar.py

* Escribir un nombre
* Seleccionar una categoria de preguntas
* Seleccionar dificultad
* Dar click en el botón "Empezar"
* Dar click en la opción deseada
* Después de cada pregunta: Click en el botón de "Próxima pregunta"

## Características

* Interfaz gráfica moderna con CustomTkinter.
* Más de 20 categorías disponibles.
* Selección de dificultad:
  * Fácil
  * Media
  * Difícil
  * Aleatoria.
* Categoría aleatoria opcional.
* Sistema de puntuación basado en la velocidad de respuesta.
* Temporizador de 30 segundos por pregunta.
* Precarga de preguntas en segundo plano para minimizar tiempos de espera.
* Traducción automática de preguntas y respuestas al español.
* Sistema de comodines:
  * **50:50**: elimina dos respuestas incorrectas.
  * **Pasar pregunta**: permite omitir una pregunta.
* Guardado automático de estadísticas de cada partida en un archivo CSV.

## Estructura del proyecto

```text
proyecto/
│
├── modulos/
│   ├── Historial.py
│   ├── Interfaz.py
│   ├── Jugador.py
│   └── Pregunta.py
│
├── Ejecutar.py
├── Tprequestl.py
├── partidas.csv
├── requirements.txt
├── .gitignore
└── README.md
```

## Descripción de módulos

### Jugador.py

Gestiona la información del jugador durante una partida:

* Nombre
* Puntaje acumulado
* Cantidad de aciertos
* Tiempo límite por pregunta
* Estado de los comodines disponibles

También calcula los puntos obtenidos según el tiempo utilizado para responder y controla que cada comodín solo pueda utilizarse una vez por partida.

### Pregunta.py

Módulo encargado de la comunicación con Open Trivia Database

Funciones principales:

* Carga de preguntas desde la API: url = "https://opentdb.com/api.php?amount=3&type=multiple"
* Obtener preguntas de opción múltiple
* Traducir preguntas, respuestas y categorías al español mediante Deep Translator
* Preparar los datos para que puedan ser utilizados por la interfaz gráfica

### Interfaz.py

Contiene toda la lógica visual y de interacción con el jugador

### Historial.py

Responsable de registrar los resultados de cada partida en un archivo CSV

### Tprequestl.py

Script utilizado durante el desarrollo para realizar pruebas de conexión con la API Open Trivia Database y verificar el proceso de traducción de preguntas y respuestas

## Sistema de puntuación

Cada respuesta correcta puede otorgar hasta **100 puntos**

```python
puntos = round(100 * (tiempo_restante / tiempo_total))
```

## Historial de partidas

Los resultados se almacenan automáticamente en:

```text
partidas.csv
```

## Requisitos

### Python

Proyecto desarrollado y probado utilizando:

```text
Python 3.14
```

### Dependencias

```bash
pip install -r requirements.txt
```

* requests>=2.31,<3
* deep-translator>=1.11,<2
* customtkinter>=5.2,<6
* pandas>=2.2,<4