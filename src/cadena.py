# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Pruebas iniciales de LangChain para mi proyecto de deteccion de duplicidad en cuentas medicas.
from dotenv import load_dotenv
import os
from langchain_google_genai import ChatGoogleGenerativeAI #Modelo
from langchain_core.prompts import PromptTemplate #Plantilla -> Prompt dinamico
from langchain_core.output_parsers import StrOutputParser #Parsea la respuesta y la transforma en solo textos
from langchain_core.prompts import ChatPromptTemplate #Plantilla que incluye rol del sistema e instruccion

load_dotenv()

#api_key = os.getenv("API_KEY_AI")
#modelo = ChatGoogleGenerativeAI(model="gemini-3.6-flash", api_key=api_key)
modelo = ChatGoogleGenerativeAI(model="gemini-3.6-flash")
#respuesta = modelo.invoke("¿Que es un token?")
#print(respuesta.content)

#f-strings
plantilla = PromptTemplate.from_template(
    "Explica el concepto de {tema} en un párrafo, para alguien que recién comienza en {area}"
)

#prompt = plantilla.invoke(
#    {"tema": "tokenizacion", "area": "procesamiento de texto"}
#)

#print(prompt.text)

cadena_simple = plantilla | modelo | StrOutputParser()

respuesta = cadena_simple.invoke(
    {"tema": "embedding", "area": "búsqueda semántica"}
)

print(respuesta)

plantilla_conrol = ChatPromptTemplate.from_messages([
    ("system", "Eres un experto en el área correspondiente, vas a responder siempre con texto simple para el usuario"),
    ("human", "Explica el concepto de {tema} en un párrafo, para alguien que recien comienza en {area}")
])