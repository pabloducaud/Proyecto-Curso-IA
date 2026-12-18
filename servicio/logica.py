# Mi funcionalidad, sin nada de HTTP. La API solo necesita que responder() devuelva (texto, fuentes).
# Aqui solo elijo con que componentes corre la cadena (ver cadena.py):
#   - real: mi indice Chroma persistido + Gemini. Se construye la primera vez que se usa, nunca al importar,
#     asi el servicio arranca y muestra /docs aunque no haya clave.
#   - simulado: reglas fijas en memoria, sin red ni tokens. Se activa con la variable MODO_SIMULADO=1
#     y es el que usan las pruebas, el registro de pruebas y los escenarios de extremo a extremo.
import logging
import os

from servicio import analisis, cadena
from servicio.seguridad import validar_pregunta

logger = logging.getLogger("servicio")
MODELO = os.getenv("MODELO_CHAT", "gemini-3.6-flash")
K = 3
# relevancia minima de un fragmento para llegar al modelo. La medi con 13 preguntas de mis reglas
# (minimo 0.58) y 4 ajenas (maximo 0.56, la mas cercana al dominio); 0.5 corta lo claramente ajeno.
UMBRAL_RELEVANCIA = float(os.getenv("UMBRAL_RELEVANCIA", "0.5"))

_motor_real = None


def _modo_simulado():
    return os.getenv("MODO_SIMULADO") == "1"


def _obtener_motor_real():
    """Devuelvo (buscador, modelo) reales; los construyo la primera vez que se piden."""
    global _motor_real
    if _motor_real is None:
        # imports aqui adentro: no se cargan ni se pide la clave hasta la primera consulta real
        from langchain_google_genai import ChatGoogleGenerativeAI

        from servicio import config
        from src.rag_indexer import cargar_corpus, crear_chunks, indexar_corpus

        config.clave_modelo()  # si falta la clave falla aqui, con un mensaje claro
        # indexacion incremental: en un contenedor nuevo crea el indice; si ya existe y no cambio, no gasta embeddings
        vectorstore, _ = indexar_corpus(crear_chunks(cargar_corpus()))
        _motor_real = (
            cadena.BuscadorChroma(vectorstore, k=K, umbral=UMBRAL_RELEVANCIA),
            cadena.ModeloReal(ChatGoogleGenerativeAI(model=MODELO, temperature=0)),
        )
    return _motor_real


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


def analizar_cuenta(prestaciones):
    """RF-04: devuelvo (cantidad de lineas, hallazgos). Es un motor de reglas: no usa modelo ni clave."""
    return analisis.analizar(prestaciones)


def responder(pregunta):
    # valido primero: una inyeccion se bloquea con 400 aunque falte la clave o el indice
    validar_pregunta(pregunta)
    if _modo_simulado():
        return cadena.ejecutar(pregunta)
    buscador, modelo = _obtener_motor_real()
    return cadena.ejecutar(pregunta, buscador, modelo)
