# Mi funcionalidad, sin nada de HTTP. La API solo necesita que responder() devuelva (texto, fuentes).
# Hay dos motores:
#   - real: mi indice Chroma persistido + Gemini. Se construye la primera vez que se usa, nunca al importar,
#     asi el servicio arranca y muestra /docs aunque no haya clave.
#   - simulado: reglas fijas en memoria, sin red ni tokens. Se activa con la variable MODO_SIMULADO=1
#     y es el que usan las pruebas y el registro de pruebas.
import logging
import os

from src.logging_rag import detectar_inyeccion, procesar_consulta

logger = logging.getLogger("servicio")
SIN_INFORMACION = "No encuentro esa informacion en las reglas de duplicidad."
MODELO = os.getenv("MODELO_CHAT", "gemini-3.6-flash")
K = 3
# relevancia minima de un fragmento para llegar al modelo. La medi con 13 preguntas de mis reglas
# (minimo 0.58) y 4 ajenas (maximo 0.56, la mas cercana al dominio); 0.5 corta lo claramente ajeno.
UMBRAL_RELEVANCIA = float(os.getenv("UMBRAL_RELEVANCIA", "0.5"))


class IntentoDeInyeccionError(Exception):
    """La pregunta intenta cambiar las instrucciones del sistema (capa 3 contra prompt injection)."""


# Reglas del motor simulado. Cada una apunta a un archivo real de mi corpus.
REGLAS_SIMULADAS = [
    {
        "fuente": "medicamentos_dosis.md",
        "palabras": ("paracetamol", "medicament", "dosis"),
        "texto": "Un medicamento repetido el mismo dia no es duplicado si cada linea es una dosis en un horario distinto [1].",
    },
    {
        "fuente": "nombres_equivalentes.md",
        "palabras": ("hemograma", "equivalente", "mismo examen", "ecg", "electrocardiograma"),
        "texto": "Dos nombres distintos pueden ser la misma prestacion: se decide con el catalogo de equivalencias [1].",
    },
    {
        "fuente": "insumos_repetidos.md",
        "palabras": ("insumo", "guantes", "jeringa", "gasa"),
        "texto": "Un insumo repetido es posible duplicado solo si coinciden insumo, cantidad y hora [1].",
    },
]

_motor_real = None


def _modo_simulado():
    return os.getenv("MODO_SIMULADO") == "1"


def validar_pregunta(pregunta):
    """Capa 3: si la pregunta trae un patron sospechoso, no llego al modelo."""
    if detectar_inyeccion(pregunta):
        raise IntentoDeInyeccionError("Consulta bloqueada por seguridad.")


def _responder_simulado(pregunta):
    texto = pregunta.lower()
    for regla in REGLAS_SIMULADAS:
        if any(palabra in texto for palabra in regla["palabras"]):
            return regla["texto"], [regla["fuente"]]
    return SIN_INFORMACION, []


def _obtener_motor_real():
    global _motor_real
    if _motor_real is None:
        # imports aqui adentro: no se cargan ni se pide la clave hasta la primera consulta real
        from langchain_google_genai import ChatGoogleGenerativeAI

        from servicio import config
        from src.rag_indexer import cargar_corpus, crear_chunks, indexar_corpus

        config.clave_modelo()  # si falta la clave falla aqui, con un mensaje claro
        # indexacion incremental: en un contenedor nuevo crea el indice; si ya existe y no cambio, no gasta embeddings
        vectorstore, _ = indexar_corpus(crear_chunks(cargar_corpus()))
        _motor_real = (vectorstore, ChatGoogleGenerativeAI(model=MODELO, temperature=0))
    return _motor_real


def _responder_real(pregunta):
    vectorstore, modelo = _obtener_motor_real()
    resultado = procesar_consulta(pregunta, vectorstore, modelo, k=K, umbral=UMBRAL_RELEVANCIA)
    # sin fuentes (nada relevante o el modelo no cito) respondo siempre con el mismo mensaje fijo
    if not resultado["fuentes"]:
        return SIN_INFORMACION, []
    return resultado["respuesta"].strip(), resultado["fuentes"]


def motor_activo():
    return "simulado" if _modo_simulado() else "real"


def precalentar():
    """Construyo el motor real al arrancar para que la primera consulta no pague ese tiempo.
    Si falta la clave o el indice, el servicio arranca igual y el error aparece al consultar."""
    if _modo_simulado():
        return
    try:
        _obtener_motor_real()
    except Exception as error:
        logger.warning("no se pudo precalentar el motor real: %s", type(error).__name__)


def responder(pregunta):
    validar_pregunta(pregunta)
    if _modo_simulado():
        return _responder_simulado(pregunta)
    return _responder_real(pregunta)
