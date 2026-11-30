Quiz-interactivo-python

Trabajo Práctico Integrador para la materia Laboratorio 2.

Quiz Interactivo Python.
Programa de preguntas utilizando una API, con interfaz gráfica y sistema de putos por tiempo.
son 10 preguntas, cada una con 30 seg para responder. 

Funcionalidades:
* Carga de preguntas desde la API: url = "https://opentdb.com/api.php?amount=3&type=multiple"
* Entorno gráfico utilizando customtkinter
* Las partidas son guardadas en un rachivo "partidas.csv"

Requisitos previos:
* python >= 3.13
* requests>=2.31,<3
* deep-translator>=1.11,<2
* customtkinter>=5.2,<6
* pandas>=2.2,<4

Instalación y uso:
* Instalación de requerimientos: pip install -r requirements.txt
* Descargar desde:https://github.com/TomasDCU/Quiz-interactivo-python
* Ejecutar el archivo Ejecutar.py

* Escribir un nombre
* Seleccionar una categoria de preguntas
* Seleccionar dificultad
* Dar click en el botón "Empezar"
* Dar click en la pregunta deseada
* Después de cada pregunta: Click en el botón de "Próxima pregunta"
