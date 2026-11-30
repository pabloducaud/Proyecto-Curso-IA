# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Recupero reglas de mi corpus para responder sobre duplicidades en cuentas medicas.
import re
import sys

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from .rag_indexer import cargar_vectorstore, construir_prompt

# Recuperacion semantica + prompt dinamico con citas, sobre mi corpus de reglas de auditoria.
# Uso (desde la raiz):  python -m src.recuperacion            (modelo del proyecto)
#                       python -m src.recuperacion <modelo>    (por ejemplo gemini-3.1-flash-lite)

PREGUNTAS = [
    "¿Cuándo dos sesiones de kinesiología del mismo día cuentan como duplicadas?",
    "¿Es duplicado cobrar una radiografía de rodilla derecha y otra de rodilla izquierda?",
    # Pregunta que el corpus no cubre: el modelo debe decir que no tiene informacion.
    "¿Cuál es el precio de una resonancia magnética en la clínica?",
]


def texto_de(respuesta):
    """Gemini puede devolver el contenido como lista de partes; lo dejo como texto simple."""
    contenido = respuesta.content
    if isinstance(contenido, list):
        return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in contenido)
    return contenido


def extraer_citas(texto_respuesta, citas):
    """Busca los [n] de la respuesta y los traduce a su fuente. Un numero que no estaba
    en el contexto es una cita inventada por el modelo y se marca como invalida."""
    numeros = sorted({int(n) for n in re.findall(r"\[(\d+)\]", texto_respuesta)})
    return {n: citas.get(n, "CITA INVALIDA (no estaba en el contexto)") for n in numeros}


if __name__ == "__main__":
    load_dotenv()
    nombre_modelo = sys.argv[1] if len(sys.argv) > 1 else "gemini-3.6-flash"
    modelo = ChatGoogleGenerativeAI(model=nombre_modelo, temperature=0)
    vectorstore = cargar_vectorstore() #se reconecta al indice, no reindexa

    for pregunta in PREGUNTAS:
        prompt, citas, recuperados = construir_prompt(pregunta, vectorstore, k=3)
        print("\n" + "=" * 70)
        print("Pregunta:", pregunta)
        print("Chunks recuperados:", [c.id for c in recuperados])
        print("Mapa de citas:", citas)

        try:
            respuesta = texto_de(modelo.invoke(prompt))
        except Exception as error:
            primera_linea = str(error).splitlines()[0][:200] if str(error) else type(error).__name__
            raise SystemExit(f"No se pudo generar la respuesta ({type(error).__name__}): {primera_linea}")

        print("Respuesta:", respuesta.strip())
        print("Citas usadas:", extraer_citas(respuesta, citas) or "ninguna")
