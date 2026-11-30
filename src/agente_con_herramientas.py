from datetime import datetime
import unicodedata

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI #Modelo
from langchain_core.tools import tool #Herramienta
from langchain_classic.agents import (
    AgentExecutor, #Ejecuta el agente
    create_tool_calling_agent
)
from langchain_core.prompts import (
    ChatPromptTemplate, #Me permite agregar mis system_instructions y user(human)
    MessagesPlaceholder, #Me permite agregar un placeholder para los mensajes
)

# Agente de mi proyecto: ayuda a un auditor a revisar si una cuenta medica tiene prestaciones duplicadas.
# Estas dos herramientas son de solo lectura (riesgo bajo): consultan datos, no cambian nada.
# Los datos del catalogo son ficticios.

#=== Catalogo de equivalencias (ficticio) ===
# Nombre oficial -> otros nombres con los que suele aparecer en una cuenta
CATALOGO = {
    "Radiografía de tórax": ["Rx tórax", "Rx de tórax", "Placa de tórax"],
    "Tomografía computada de encéfalo": ["TAC de cerebro", "TAC cerebral", "TC de encéfalo"],
    "Consulta médica": ["Atención médica ambulatoria", "Control médico"],
    "Electrocardiograma": ["ECG", "EKG"],
    "Ecografía abdominal": ["Eco abdominal"],
    "Hemograma": ["Recuento sanguíneo completo"],
}

# Ventana de referencia para considerar dos prestaciones "casi a la misma hora".
# Es estricta: justo 4 horas ya no cuenta como dentro de la ventana.
VENTANA_MINUTOS = 240


def normalizar_nombre(texto: str) -> str:
    """Minusculas y sin tildes, para comparar nombres de prestaciones."""
    sin_tildes = unicodedata.normalize("NFD", texto)
    return "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn").lower().strip()


def extraer_texto_salida(salida) -> str:
    """Gemini a veces entrega la respuesta como lista de partes; la dejo como texto simple."""
    if isinstance(salida, list):
        return "".join(
            parte.get("text", "") if isinstance(parte, dict) else str(parte)
            for parte in salida
        )
    return salida


#Tool/Herramienta es una funcion comun de Python. La descripcion en lenguaje natural es lo que el modelo lee para decidir si la elige
@tool
def buscar_prestaciones_equivalentes(nombre_a: str, nombre_b: str) -> str:
    """Indica si dos nombres de prestación de una cuenta médica corresponden a la
    misma prestación (por ejemplo 'Rx tórax' y 'Radiografía de tórax'), según el
    catálogo de equivalencias. Usar cuando haya que decidir si dos líneas de una
    cuenta con nombres distintos son en realidad la misma prestación."""
    a = normalizar_nombre(nombre_a)
    b = normalizar_nombre(nombre_b)

    for oficial, alias in CATALOGO.items():
        nombres = {normalizar_nombre(oficial)} | {normalizar_nombre(x) for x in alias}
        if a in nombres and b in nombres:
            return (
                f"Sí: '{nombre_a}' y '{nombre_b}' son la misma prestación "
                f"(nombre oficial: {oficial})."
            )

    return (
        f"No hay una equivalencia registrada entre '{nombre_a}' y '{nombre_b}' "
        f"en el catálogo."
    )


@tool
def calcular_diferencia_horas(hora_inicio: str, hora_fin: str) -> str:
    """Calcula cuántos minutos hay entre dos horas con formato HH:MM (por ejemplo
    '10:00' y '12:00') e indica si están dentro de la ventana de 4 horas. Usar
    cuando haya que saber si dos cobros de una misma prestación ocurrieron casi
    a la misma hora."""
    try:
        inicio = datetime.strptime(hora_inicio.strip(), "%H:%M")
        fin = datetime.strptime(hora_fin.strip(), "%H:%M")
    except ValueError:
        return "Formato de hora no válido. Usa HH:MM, por ejemplo 10:00."

    minutos = int((fin - inicio).total_seconds() // 60)
    if minutos < 0:
        return "La hora de fin es anterior a la hora de inicio."

    dentro = "sí" if minutos < VENTANA_MINUTOS else "no"
    return (
        f"Diferencia: {minutos} minutos. "
        f"Dentro de la ventana de {VENTANA_MINUTOS // 60} horas: {dentro}."
    )


herramientas = [buscar_prestaciones_equivalentes, calcular_diferencia_horas] #Lista de herramientas

#Plantilla, con system_instructions
prompt_agente = ChatPromptTemplate.from_messages([
    (
        "system",
        "Eres un auditor de cuentas médicas. Usa las herramientas para verificar "
        "equivalencias de prestaciones y diferencias de hora antes de afirmar que "
        "hay duplicados. No inventes datos que las herramientas no te hayan dado."
    ),
    (
        "human", "{entrada}"
    ),
    MessagesPlaceholder("agent_scratchpad") #El espacio donde LangChain anota que herramientas llamo mi agente y que devolvieron
])


def construir_agente(modelo):
    # Recibo el modelo como parametro para poder probar sin llamar a la API.
    #Agente: modelo, herramientas, prompt
    agente = create_tool_calling_agent(modelo, herramientas, prompt_agente)

    #Orquestador: controla el ciclo razonar-actuar-observar
    return AgentExecutor(
        agent=agente,
        tools=herramientas,
        verbose=True, #Imprime los pasos que va siguiendo
        return_intermediate_steps=True, #Para poder verificar que herramienta uso en cada caso
    )


if __name__ == "__main__":
    load_dotenv()
    modelo = ChatGoogleGenerativeAI(model="gemini-3.6-flash")
    ejecutor_agente = construir_agente(modelo)

    # Hago dos pruebas manuales: espero que cada entrada dispare una herramienta distinta.
    casos = [
        ("¿'Rx tórax' y 'Radiografía de tórax' son la misma prestación?", "buscar_prestaciones_equivalentes"),
        ("¿Cuántos minutos hay entre las 10:00 y las 12:00, y entran en la ventana?", "calcular_diferencia_horas"),
    ]

    for entrada, herramienta_esperada in casos:
        resultado = ejecutor_agente.invoke({"entrada": entrada})
        usadas = [accion.tool for accion, _ in resultado["intermediate_steps"]]
        print("\nRespuesta:", extraer_texto_salida(resultado["output"]))
        print("Herramientas usadas:", usadas)
        print("¿Eligió la esperada?", herramienta_esperada in usadas)
