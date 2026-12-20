# Mi funcionalidad, sin nada de HTTP. La API solo necesita que responder() devuelva (texto, fuentes).
# Aqui solo elijo con que componentes corre la cadena (ver cadena.py):
#   - real: mi indice Chroma persistido + Gemini. Se construye la primera vez que se usa, nunca al importar,
#     asi el servicio arranca y muestra /docs aunque no haya clave.
#   - simulado: reglas fijas en memoria, sin red ni tokens. Se activa con la variable MODO_SIMULADO=1
#     y es el que usan las pruebas, el registro de pruebas y los escenarios de extremo a extremo.
import logging
import os
import time

from servicio import analisis, cadena, config, registro
from servicio.prompts import VERSION_PROMPT
from servicio.seguridad import IntentoDeInyeccionError, limpiar_salida, validar_pregunta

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
            # sin temperature: gemini-3.6-flash usa valores de muestreo fijos, la ignora y deja un aviso en cada consulta
            cadena.ModeloReal(ChatGoogleGenerativeAI(model=MODELO)),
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


def _pregunta_para_registro(pregunta):
    """La pregunta tal como llego, salvo lo que tenga forma de clave: eso no debe quedar en ningun archivo."""
    return limpiar_salida(pregunta)


def _registrar_bloqueada(pregunta, reglas):
    """Dejo en logs/bloqueadas.jsonl el ataque completo, para que una persona revise que se intento (D-10)."""
    registro.escribir(
        {
            "fecha": registro.ahora(),
            "operacion": "consulta",
            "estado": "bloqueada",
            "motor": motor_activo(),
            "reglas": reglas,
            "pregunta": _pregunta_para_registro(pregunta),
        },
        registro.ruta_de_bloqueadas(),
    )


def _registrar_consulta(pregunta, estado, medidas, inicio, fuentes):
    """Dejo en logs/consultas.jsonl una linea de esta consulta, con su pregunta (D-09). Nunca guardo la respuesta."""
    etapas = dict(medidas.get("etapas_ms", {}))
    etapas["total"] = round((time.perf_counter() - inicio) * 1000, 2)
    tokens = medidas.get("tokens", {"entrada": 0, "salida": 0, "estimados": False})
    if _modo_simulado() or not (tokens["entrada"] or tokens["salida"]):
        costo = 0.0  # no hubo llamada a un modelo de pago
    else:
        costo = registro.costo_estimado(MODELO, tokens["entrada"], tokens["salida"])
    registro.escribir(
        {
            "fecha": registro.ahora(),
            "operacion": "consulta",
            "pregunta": _pregunta_para_registro(pregunta),
            "estado": estado,
            "motor": motor_activo(),
            "version_prompt": VERSION_PROMPT,
            "longitud_pregunta": len(pregunta),
            "huella_pregunta": registro.huella(pregunta),
            "fragmentos": medidas.get("fragmentos", 0),
            "fuentes": fuentes,
            "latencia_ms": etapas,
            "tokens_entrada": tokens["entrada"],
            "tokens_salida": tokens["salida"],
            "tokens_estimados": tokens["estimados"],
            "costo_usd": costo,
        }
    )


def analizar_cuenta(prestaciones):
    """RF-04: devuelvo (cantidad de lineas, hallazgos). Es un motor de reglas: no usa modelo ni clave."""
    inicio = time.perf_counter()
    estado, cantidad, hallazgos = "ok", len(prestaciones), []
    try:
        cantidad, hallazgos = analisis.analizar(prestaciones)
        return cantidad, hallazgos
    except Exception:
        estado = "error"
        raise
    finally:
        total = round((time.perf_counter() - inicio) * 1000, 2)
        registro.escribir(
            {
                "fecha": registro.ahora(),
                "operacion": "analisis",
                "estado": estado,
                "motor": "reglas",
                "prestaciones": cantidad,
                "hallazgos": len(hallazgos),
                "latencia_ms": {"analizar": total, "total": total},
                "tokens_entrada": 0,
                "tokens_salida": 0,
                "tokens_estimados": False,
                "costo_usd": 0.0,
            }
        )


def responder(pregunta):
    medidas = {}
    inicio = time.perf_counter()
    estado, fuentes = "error", 0
    try:
        # valido primero: una inyeccion se bloquea con 400 aunque falte la clave o el indice
        with registro.etapa(medidas.setdefault("etapas_ms", {}), "validar"):
            validar_pregunta(pregunta)
        if _modo_simulado():
            texto, lista = cadena.ejecutar(pregunta, medidas=medidas)
        else:
            buscador, modelo = _obtener_motor_real()
            texto, lista = cadena.ejecutar(pregunta, buscador, modelo, medidas)
        estado, fuentes = medidas.get("resultado", "ok"), len(lista)
        return texto, lista
    except IntentoDeInyeccionError as ataque:
        estado = "bloqueada"
        _registrar_bloqueada(pregunta, ataque.reglas)
        raise
    except config.ConfiguracionIncompleta:
        estado = "configuracion_incompleta"
        raise
    finally:
        _registrar_consulta(pregunta, estado, medidas, inicio, fuentes)
