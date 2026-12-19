#Herramientas de mi auditor de duplicidad
#Memoria de la conversacion
#Supervision humana y trazabilidad de las anulaciones

import copy
import json
import queue
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnableLambda
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_classic.agents import (
    AgentExecutor,
    create_tool_calling_agent,
)

from pydantic import BaseModel, Field
from langchain_core.chat_history import InMemoryChatMessageHistory #Crear el historial en base a la sesion
from langchain_core.runnables.history import RunnableWithMessageHistory #Encapsular mi agente para que implemente la memoria

from .logging_rag import huella
from .agente_con_herramientas import (
    buscar_prestaciones_equivalentes,
    calcular_diferencia_horas,
    extraer_texto_salida,
    normalizar_nombre,
)

# Agente de mi proyecto: un auditor de cuentas medicas.
# Herramientas de solo lectura (riesgo bajo): consultar_cuenta, buscar_prestaciones_equivalentes,
# calcular_diferencia_horas. Herramienta de riesgo alto: anular_prestacion_duplicada (pide aprobacion humana).

RAIZ = Path(__file__).resolve().parents[1]
RUTA_TRAZAS = RAIZ / "resultados/trazas_agente.jsonl"


#=== Persistencia y Analisis de Trazabilidad ===
def _resumen(texto) -> dict:
    """Largo y huella de un texto, sin guardar el texto (puede traer datos de un paciente)."""
    if not isinstance(texto, str):
        texto = json.dumps(texto, ensure_ascii=False, sort_keys=True)
    return {"len": len(texto), "huella": huella(texto)}


def registrar_traza(session_id: str, entrada: str, resultado: dict) -> None:
    """Guardo una interaccion del agente como una linea JSON: que herramientas se usaron,
    y largo y huella de cada texto. Nunca guardo la pregunta, los argumentos ni la respuesta en claro."""
    registro = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id,
        "entrada": _resumen(entrada),
        "acciones": [
            {
                "herramienta": accion.tool,
                "argumentos": _resumen(accion.tool_input),
                "observacion": _resumen(observacion)
            }
            for accion, observacion in resultado.get("intermediate_steps", [])
        ],
        "respuesta_final": _resumen(resultado.get("output", ""))
    }

    with open(RUTA_TRAZAS, "a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")


#=== Auditoria/Human in the Loop ===
registro_aprobaciones = []


def esperar_aprobacion(mensaje: str, tiempo_limite_segundos: float = 60) -> bool:
    # Espero la respuesta de un humano en un hilo aparte (funciona tambien en Windows).
    # Si no responde a tiempo, asumo que no aprueba.
    cola_respuesta = queue.Queue()

    def pedir_entrada():
        try:
            texto = input(mensaje)
            cola_respuesta.put(texto.strip().lower())
        except (EOFError, KeyboardInterrupt):
            cola_respuesta.put("")

    hilo = threading.Thread(target=pedir_entrada, daemon=True)
    hilo.start()

    try:
        respuesta = cola_respuesta.get(timeout=tiempo_limite_segundos)
        # Acepto "s", "si" y "si"; cualquier otra cosa (incluido Enter vacio) es un rechazo.
        aprobado = respuesta in ("s", "si", "sí")
        print(f"Respuesta del supervisor: '{respuesta}' -> {'APROBADO' if aprobado else 'RECHAZADO'}")
        return aprobado
    except queue.Empty:
        print("Tiempo de espera agotado. Solicitud denegada por timeout")
        return False


def registrar_aprobacion(herramienta: str, argumentos: dict, aprobado: bool) -> None:
    registro_aprobaciones.append({
        "herramienta": herramienta,
        "argumentos": argumentos,
        "aprobado": aprobado,
        "fecha_hora": datetime.now().isoformat()
    })


#=== Base de datos (ficticia) ===
CUENTAS_INICIALES = {
    "CTA-1001": [
        "Radiografía de tórax 08:10",
        "Rx tórax 08:15",
        "Hemograma 09:00",
    ],
    "CTA-1002": [
        "Hemograma 10:00",
        "Perfil lipídico 10:05",
        "Glicemia 10:10",
    ],
}
CUENTAS = copy.deepcopy(CUENTAS_INICIALES)


#=== Esquemas de Validacion ===
class ArgumentosAnulacion(BaseModel):
    """Esquema para documentar y validar argumentos campo por campo ante el LLM."""
    numero_cuenta: str = Field(
        description="Número de la cuenta médica, por ejemplo 'CTA-1001'."
    )
    prestacion: str = Field(
        description="Prestación duplicada que se propone anular, tal como aparece en la cuenta, por ejemplo 'Rx tórax'."
    )
    motivo: str = Field(
        description="Motivo breve por el que se considera duplicada."
    )


#=== Herramientas ===
@tool
def consultar_cuenta(numero_cuenta: str) -> str:
    """Muestra las prestaciones de una cuenta médica con su hora, a partir de su
    número (por ejemplo 'CTA-1001'). Usar cuando el usuario pide revisar una cuenta."""
    prestaciones = CUENTAS.get(numero_cuenta)
    if prestaciones is None:
        return f"No se encontró la cuenta {numero_cuenta}."
    return f"Cuenta {numero_cuenta}: " + "; ".join(prestaciones)


@tool(args_schema=ArgumentosAnulacion)
def anular_prestacion_duplicada(numero_cuenta: str, prestacion: str, motivo: str) -> str:
    """Anula una prestación duplicada de una cuenta médica. Acción de riesgo alto: modifica
    lo que se cobra y requiere aprobación humana antes de ejecutarse. Usar solo después de
    haber verificado con las otras herramientas que la prestación realmente está duplicada."""
    prestaciones = CUENTAS.get(numero_cuenta)
    if prestaciones is None:
        return f"No se encontró la cuenta {numero_cuenta}."

    # Primero valido que la prestacion exista, para no molestar al supervisor con algo imposible.
    objetivo = normalizar_nombre(prestacion)
    coincidencias = [p for p in prestaciones if objetivo in normalizar_nombre(p)]
    if not coincidencias:
        return f"La prestación '{prestacion}' no aparece en la cuenta {numero_cuenta}."

    mensaje = (
        f"[SUPERVISIÓN HUMANA REQUERIDA] El agente propone anular '{coincidencias[0]}' "
        f"de la cuenta {numero_cuenta}. Motivo: {motivo}. ¿Aprobar? (s/n): "
    )

    #Congelo el proceso hasta que el supervisor de el visto bueno
    aprobado = esperar_aprobacion(mensaje)

    #Registro si se aprobo o se rechazo la anulacion
    registrar_aprobacion(
        herramienta="anular_prestacion_duplicada",
        argumentos={"numero_cuenta": numero_cuenta, "prestacion": prestacion, "motivo": motivo},
        aprobado=aprobado
    )

    if not aprobado:
        return "Anulación NO aprobada por el supervisor o cancelada por timeout. La cuenta no se modificó."

    prestaciones.remove(coincidencias[0])
    return f"Prestación '{coincidencias[0]}' anulada de la cuenta {numero_cuenta}."


#Listado de herramientas
herramientas = [
    consultar_cuenta,
    buscar_prestaciones_equivalentes,
    calcular_diferencia_horas,
    anular_prestacion_duplicada,
]

#=== Gestion de historial en memoria ===
historiales = {}


def obtener_historial(session_id: str):
    if session_id not in historiales:
        historiales[session_id] = InMemoryChatMessageHistory()
    return historiales[session_id]


#=== Construccion del agente ===
prompt_agente = ChatPromptTemplate.from_messages([
    (
        "system",
        "Eres un auditor de cuentas médicas. Antes de afirmar que hay duplicados, "
        "revisa la cuenta y verifica equivalencias y horas con las herramientas. "
        "Anula una prestación SOLO si el usuario te lo pide de forma explícita; "
        "si solo te pide revisar o consultar, no propongas ni intentes anular nada. "
        "Anular una prestación requiere aprobación humana: si el supervisor la "
        "rechaza, no insistas ni intentes anularla de otra forma."
    ),
    MessagesPlaceholder("chat_history"),
    ("human", "{entrada}"),
    MessagesPlaceholder("agent_scratchpad")
])


def construir_agente_con_memoria(modelo):
    # Recibo el modelo como parametro para poder probar sin llamar a la API.
    agente = create_tool_calling_agent(modelo, herramientas, prompt_agente)

    ejecutor_agente = AgentExecutor(
        agent=agente,
        tools=herramientas,
        verbose=True,
        return_intermediate_steps=True
    )

    # Gemini puede devolver la salida como lista de partes; la dejo como texto.
    limpiar_salida = RunnableLambda(
        lambda d: {**d, "output": extraer_texto_salida(d.get("output"))}
    )
    cadena_agente = ejecutor_agente | limpiar_salida

    #agente con memoria
    return RunnableWithMessageHistory(
        cadena_agente,
        obtener_historial,
        input_messages_key="entrada",
        history_messages_key="chat_history",
        output_messages_key="output"
    )


#=== Ejecucion ===
# Uso:  python -m src.agente_con_memoria lectura      (solo herramientas de lectura)
#       python -m src.agente_con_memoria aprobacion   (pide aprobacion humana: responde s o n)
if __name__ == "__main__":
    load_dotenv()
    # Segundo argumento opcional: el modelo. Por defecto uso el del proyecto.
    nombre_modelo = sys.argv[2] if len(sys.argv) > 2 else "gemini-3.6-flash"
    modelo = ChatGoogleGenerativeAI(model=nombre_modelo)
    agente_con_memoria = construir_agente_con_memoria(modelo)

    modo = sys.argv[1] if len(sys.argv) > 1 else "lectura"

    if modo == "lectura":
        session_id = "auditor_lectura"
        entrada = "Revisa la cuenta CTA-1001: ¿tiene prestaciones duplicadas? Verifícalo con las herramientas."
    elif modo == "aprobacion":
        session_id = "auditor_aprobacion"
        entrada = "En la cuenta CTA-1001, anula la prestación duplicada 'Rx tórax' (es la misma que 'Radiografía de tórax')."
    else:
        raise SystemExit("Modo no valido. Usa: lectura o aprobacion")

    config = {"configurable": {"session_id": session_id}}
    try:
        resultado = agente_con_memoria.invoke({"entrada": entrada}, config)
    except Exception as error:
        # Por ejemplo un 429 por cuota diaria: muestro un mensaje corto en vez del traceback completo.
        primera_linea = str(error).splitlines()[0][:200] if str(error) else type(error).__name__
        raise SystemExit(f"No se pudo ejecutar el agente ({type(error).__name__}): {primera_linea}")

    print("\nRespuesta:", resultado["output"])
    print("Aprobaciones registradas:", registro_aprobaciones)

    registrar_traza(session_id=session_id, entrada=entrada, resultado=resultado)
    print("Traza guardada en", RUTA_TRAZAS)
