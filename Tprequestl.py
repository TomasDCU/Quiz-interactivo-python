import html
import requests
from deep_translator import MyMemoryTranslator

# query 3 preguntas, multiple choice
url = "https://opentdb.com/api.php?amount=3&type=multiple"


response = requests.get(url)

# por si no conecta
if response.status_code == 200:
  data = response.json() # pasamso a json


 
  if data["response_code"] == 0: #esto devuelve la api si ouede entregar lo pedido
#0 :(Success) ,1:(No Results),2:(Invalid Parameter)
    preguntas = data["results"]  # el diccionario principal es "results"

    #enumerate devuelve un iterable(capaz espues lo cambio por algo mas claro)
    for i, item in enumerate(preguntas, 1):
      #Unescape limpa los simmbolos propios del html
      pregunta = html.unescape(item["question"])
      correcta = html.unescape(item["correct_answer"])
      incorrectas = [html.unescape(ans) for ans in item["incorrect_answers"]]
      traductor = MyMemoryTranslator(source='en-US', target='es-ES')
      preguntaes = traductor.translate(pregunta)
      correctaes = traductor.translate(correcta)
      incorrectases0 = traductor.translate(incorrectas[0])
      incorrectases1 = traductor.translate(incorrectas[1])
      incorrectases2 = traductor.translate(incorrectas[2])

      print(f"--- Pregunta {i} ---")
      print(f"Categoría: {item['category']}")
      print(f"Pregunta: {preguntaes}")
      print(f"✅ Respuesta Correcta: {correctaes}\n")
      print(f"❌ Incorrectas: {incorrectases0}\n")
      print(f"❌ Incorrectas: {incorrectases1}\n")
      print(f"❌ Incorrectas: {incorrectases2}\n")
  else:
    print("La API no devolvió resultados válidos.")
else:
  print(f"Error de conexión: {response.status_code}")