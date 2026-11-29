from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI #Modelo
from langchain_core.prompts import PromptTemplate #Plantilla -> Prompt dinamico
from langchain_core.output_parsers import StrOutputParser #Convierte la respuesta del modelo en texto simple

# Caso de mi proyecto: revisar una cuenta medica y avisar si tiene prestaciones duplicadas.
# Cada paso tiene una sola responsabilidad y usa lo que produjo el paso anterior.

# Paso 1: leer la cuenta y sacar la lista de prestaciones con su hora.
plantilla_extraccion = PromptTemplate.from_template(
    "Lee la siguiente cuenta médica y devuelve solo la lista de prestaciones "
    "con su hora, una por línea, sin numeración ni comentarios:\n\n{cuenta}"
)

# Paso 2: de esa lista, marcar cuales podrian estar duplicadas y por que.
plantilla_duplicadas = PromptTemplate.from_template(
    "De esta lista de prestaciones, indica cuáles podrían estar duplicadas "
    "(la misma prestación repetida o con otro nombre) y el motivo, una por "
    "línea. Si no hay ninguna, responde solo: ninguna.\n\n{prestaciones}"
)

# Paso 3: redactar el resumen corto para el auditor, con el nivel de riesgo.
plantilla_resumen = PromptTemplate.from_template(
    "Con estos hallazgos, escribe una sola oración para el auditor que diga si "
    "hay duplicados y el riesgo de devolución (alto, medio o bajo). Si no hay "
    "duplicados, dilo así:\n\n{hallazgos}"
)


def construir_cadena(modelo):
    # Recibe el modelo como parametro para poder reemplazarlo por un mock en las pruebas.
    # Devuelve la chain armada, sin ejecutarla.
    return (
        plantilla_extraccion
        | modelo
        | StrOutputParser()
        | (lambda prestaciones: {"prestaciones": prestaciones})
        | plantilla_duplicadas
        | modelo
        | StrOutputParser()
        | (lambda hallazgos: {"hallazgos": hallazgos})
        | plantilla_resumen
        | modelo
        | StrOutputParser()
    )


if __name__ == "__main__":
    load_dotenv()
    modelo = ChatGoogleGenerativeAI(model="gemini-3.6-flash")
    cadena = construir_cadena(modelo)

    cuenta = (
        "Cuenta A: 1) Radiografía de tórax 08:10. "
        "2) Rx tórax 08:15. 3) Hemograma 09:00."
    )
    resultado = cadena.invoke({"cuenta": cuenta})
    print(resultado)
