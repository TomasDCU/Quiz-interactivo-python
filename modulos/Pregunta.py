import html
import requests
from deep_translator import MyMemoryTranslator

class Pregunta():
    def __init__(self,categoria):


        self.categoria = categoria



    def devolver_pregunta(self,cantidad,dificultad):
        lista_retorno = []


       


            
        # query  cantidad preguntas, multiple choice
        url = f"https://opentdb.com/api.php?amount={cantidad}&category={self.categoria}&difficulty={dificultad}&type=multiple"
        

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
                    preguntaen = html.unescape(item["question"])
                    correctaen = html.unescape(item["correct_answer"])
                    incorrectasen = [html.unescape(ans) for ans in item["incorrect_answers"]]
                    traductor = MyMemoryTranslator(source='en-US', target='es-ES')
                    preguntaes = traductor.translate(preguntaen)
                    resp_corr = traductor.translate(correctaen)
                    resp_erro1 = traductor.translate(incorrectasen[0])
                    resp_erro2 = traductor.translate(incorrectasen[1])
                    resp_erro3 = traductor.translate(incorrectasen[2])
                    categoriaes = traductor.translate(item['category'])

                    print(f"--- Pregunta {i} ---")
                    print(f"Categoría: {categoriaes}")
                    print(f"Dificultad: {dificultades}")
                    print(f"Pregunta: {preguntaes}")
                    print(f"✅ Respuesta Correcta: {resp_corr}\n")
                    print(f"❌ Incorrectas: {resp_erro1}\n")
                    print(f"❌ Incorrectas: {resp_erro2}\n")
                    print(f"❌ Incorrectas: {resp_erro3}\n")
                    lista_retorno.append([categoriaes,preguntaes, resp_corr, resp_erro1, resp_erro2, resp_erro3])
            else:
                    print("La API no devolvió resultados válidos.")
        else:
            print(f"Error de conexión: {response.status_code}")
        
        return lista_retorno


