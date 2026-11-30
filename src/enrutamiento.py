from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI #Modelo
from langchain_core.prompts import PromptTemplate #Plantilla -> Prompt dinamico
from langchain_core.output_parsers import StrOutputParser #Parsea la respuesta y la transforma en solo texto
from langchain_core.runnables import (RunnableBranch, RunnablePassthrough, RunnableLambda) #Bifurcaciones/Branches/Ramificaciones

import logging #Generar un archivo de log con los errores que se presenten

logger = logging.getLogger(__name__)


def configurar_logging():
    # Lo dejo en una funcion para que importar este modulo (por ejemplo en las pruebas)
    # no cree ni escriba el archivo error.log. Solo se activa al ejecutar el archivo.
    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s", #2026-11-04 16:40 [WARNING] main: no se pudo ejecutar x
        datefmt="%Y-%m-%d %H:%M:%S",
        filename="error.log",
        filemode="a", #Agrega al final del archivo la nueva linea, no lo sobreescribe
        encoding="utf-8",
        force=True
    )


# Caso de mi proyecto: un auditor escribe un mensaje y el flujo decide que camino tomar.
#   revision         -> pide revisar si una cuenta tiene prestaciones duplicadas
#   devolucion       -> pregunta por una cuenta que la aseguradora devolvio
#   consulta_general -> cualquier otra cosa (ruta por defecto)

plantilla_clasificacion = PromptTemplate.from_template(
    "Clasifica el siguiente mensaje de un auditor de cuentas médicas en una sola "
    "palabra: revision (pide revisar si una cuenta tiene prestaciones duplicadas), "
    "devolucion (consulta por una cuenta devuelta por la aseguradora) o "
    "consulta_general (cualquier otra cosa). Responde solo con esa palabra.\n\n{mensaje}"
)

plantilla_revision = PromptTemplate.from_template(
    "Eres un auditor de cuentas médicas. Revisa la cuenta del mensaje e indica en "
    "una oración qué prestaciones podrían estar duplicadas y el riesgo de "
    "devolución (alto, medio o bajo), o que no hay duplicados:\n\n{mensaje}"
)

plantilla_devolucion = PromptTemplate.from_template(
    "Responde con empatía a esta consulta sobre una cuenta devuelta por la "
    "aseguradora: reconoce el problema, menciona las causas más frecuentes (por "
    "ejemplo prestaciones duplicadas) y propone revisar la cuenta antes de "
    "reenviarla:\n\n{mensaje}"
)

plantilla_consulta = PromptTemplate.from_template(
    "Responde con precisión y en pocas líneas esta consulta sobre auditoría de "
    "cuentas médicas:\n\n{mensaje}"
)


def construir_paso_clasificacion(modelo):
    return (
        plantilla_clasificacion
        | modelo
        | StrOutputParser()
        | (lambda texto: texto.strip().lower()) #Elimina espacios y pasa a minusculas
    )


def construir_rutas(modelo):
    # Las tres rutas de destino, cada una con su propio prompt.
    cadena_revision = plantilla_revision | modelo | StrOutputParser()
    cadena_devolucion = plantilla_devolucion | modelo | StrOutputParser()
    cadena_consulta = plantilla_consulta | modelo | StrOutputParser()
    return cadena_revision, cadena_devolucion, cadena_consulta


def construir_cadena_con_enrutamiento(
    paso_clasificacion,
    cadena_revision=None,
    cadena_devolucion=None,
    cadena_consulta=None,
):
    # Cada ruta que no recibo queda como RunnablePassthrough: en mis pruebas solo paso
    # la ruta que quiero verificar.
    cadena_revision = cadena_revision or RunnablePassthrough()
    cadena_devolucion = cadena_devolucion or RunnablePassthrough()
    cadena_consulta = cadena_consulta or RunnablePassthrough()

    #Cada condicion debe ser una funcion, suele ser un lambda
    bifurcacion = RunnableBranch(
        (lambda x: x["clasificacion"] == "revision", cadena_revision), #if
        (lambda x: x["clasificacion"] == "devolucion", cadena_devolucion), #elif
        cadena_consulta #else
    )

    return (
        RunnablePassthrough.assign(clasificacion=paso_clasificacion) #agrega la clasificacion sin perder el mensaje
        | bifurcacion
    )


#Fallback: mi cadena de respaldo. Captura las caidas del LLM (RateLimitError, 401, APIConnectionError, respuestas vacias)
def fallback_con_log(x):
    logger.warning("Cadena principal fallo. Activando respuesta generica, Error: %s",
        x.get("error"))
    return "Gracias por tu mensaje. Un miembro de nuestro equipo te va a responder pronto."


respuesta_generica = RunnableLambda(
    fallback_con_log
)


def construir_cadena_devolucion_segura(cadena_devolucion):
    # La ruta de devolucion tiene su propio fallback: si cae el modelo, el resto del flujo sigue.
    return cadena_devolucion.with_fallbacks([respuesta_generica], exception_key="error")


def construir_flujo(modelo):
    # Armo el flujo completo: clasificacion + tres rutas + fallbacks.
    paso_clasificacion = construir_paso_clasificacion(modelo)
    cadena_revision, cadena_devolucion, cadena_consulta = construir_rutas(modelo)

    cadena = construir_cadena_con_enrutamiento(
        paso_clasificacion=paso_clasificacion,
        cadena_revision=cadena_revision,
        cadena_devolucion=construir_cadena_devolucion_segura(cadena_devolucion),
        cadena_consulta=cadena_consulta,
    )
    # Pongo una red de seguridad para toda la cadena.
    return cadena.with_fallbacks([respuesta_generica], exception_key="error")


def procesar_mensaje_seguro(cadena, mensaje):
    try:
        return cadena.invoke({"mensaje": mensaje})
    except Exception as error:
        logger.error("Error procesando mensaje: %s", error)
        return "No pudimos procesar tu mensaje en este momento. Intenta de nuevo más tarde."


if __name__ == "__main__": #Solamente ejecuta el siguiente bloque si se ejecuta directo el archivo. NO ejecuta si es import
    configurar_logging()
    load_dotenv()
    modelo = ChatGoogleGenerativeAI(model="gemini-3.6-flash")
    flujo = construir_flujo(modelo)

    mensaje = (
        "Revisa esta cuenta: 1) Hemograma 10:00. 2) Hemograma 10:00. "
        "3) Perfil bioquímico 10:05."
    )
    print(procesar_mensaje_seguro(flujo, mensaje))

# Entrada inicial: {"mensaje": "Revisa esta cuenta: ..."}
#                   |
#                   v
# RunnablePassthrough.assign
#   1: pasa el mensaje a paso_clasificacion -> devuelve "revision"
#   2: junta mensaje y clasificacion
#   3: devuelve {"mensaje": "...", "clasificacion": "revision"}
#                   |
#                   v
# bifurcacion (RunnableBranch)
#   clasificacion == "revision"?   SI -> cadena_revision
#   clasificacion == "devolucion"? (no se evalua si la anterior fue SI)
#   si ninguna -> cadena_consulta (ruta por defecto)
