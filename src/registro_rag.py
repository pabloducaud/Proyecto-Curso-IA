# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Mido latencia y costo del RAG de mi detector de duplicidad en cuentas medicas.
import json
import sys
import time #Latencia
from contextlib import contextmanager #administrador de contexto: mide antes y despues de una accion
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI #Modelo para instanciar gemini

from .rag_indexer import PROMPT_TEMPLATE, cargar_vectorstore, crear_embeddings, formatear_contexto

# Instrumentacion de latencia y costo de mi flujo RAG completo: embed, busqueda y generacion.
# Uso (desde la raiz):  python -m src.registro_rag            (modelo del proyecto)
#                       python -m src.registro_rag <modelo>

RAIZ = Path(__file__).resolve().parents[1]
RUTA_REGISTRO = RAIZ / "resultados/registro_latencia_costo_rag.jsonl"
MODELO = "gemini-3.6-flash"

# Precios oficiales por token (ai.google.dev/gemini-api/docs/pricing, oct 2026, vigentes hasta 31-12-2026),
# los mismos de docs/decision-arquitectura.md. USD por 1.000.000 de tokens, divididos para tener el precio por token.
PRECIOS = {
    "gemini-3.6-flash": {"entrada": 0.75 / 1_000_000, "salida": 3.75 / 1_000_000},
    "gemini-3.1-flash-lite": {"entrada": 0.25 / 1_000_000, "salida": 1.50 / 1_000_000},
}


@contextmanager
def medir(tiempos, etapa):
    inicio = time.perf_counter() #reloj de alta precision para duraciones cortas
    yield
    tiempos[etapa] = time.perf_counter() - inicio


def calcular_costo(tokens, nombre_modelo):
    """Costo de la generacion con los tokens reales que devolvio la API.
    No incluye el embedding de la pregunta (su precio no esta en mi tabla de modelos)."""
    precio = PRECIOS.get(nombre_modelo)
    if not tokens or not precio:
        return None
    costo = tokens["input_tokens"] * precio["entrada"] + tokens["output_tokens"] * precio["salida"]
    return round(costo, 8)


def registrar_consulta(pregunta, vectorstore, embeddings, chat_model, nombre_modelo, k=3):
    """Corre una consulta RAG real, midiendo tiempo por etapa y tokens reales de la respuesta."""
    tiempos = {}

    with medir(tiempos, "embed_query"): #red: 1 llamada al modelo de embeddings
        vector = embeddings.embed_query(pregunta)

    with medir(tiempos, "busqueda_vectorial"): #local: Chroma en mi propia maquina, sin red
        chunks = vectorstore.similarity_search_by_vector(vector, k=k)

    contexto, citas = formatear_contexto(chunks)
    prompt = PROMPT_TEMPLATE.format(contexto=contexto, pregunta=pregunta)

    with medir(tiempos, "generacion"): #red: 1 llamada al modelo de generacion
        respuesta = chat_model.invoke(prompt)

    tokens = dict(respuesta.usage_metadata) if respuesta.usage_metadata else None
    if tokens:
        tokens = {clave: tokens[clave] for clave in ("input_tokens", "output_tokens", "total_tokens") if clave in tokens}

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "modo": "real",
        "modelo": nombre_modelo,
        "pregunta": pregunta,
        "k": k,
        "chunks_recuperados": [c.id for c in chunks],
        "prompt_caracteres": len(prompt),
        "tiempos_ms": {etapa: round(s * 1000, 2) for etapa, s in tiempos.items()},
        "tiempo_total_ms": round(sum(tiempos.values()) * 1000, 2),
        "tokens": tokens,
        "costo_usd_generacion": calcular_costo(tokens, nombre_modelo),
    }


def guardar(registro):
    with open(RUTA_REGISTRO, "a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(registro, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    load_dotenv()
    nombre_modelo = sys.argv[1] if len(sys.argv) > 1 else MODELO

    embeddings = crear_embeddings()
    vectorstore = cargar_vectorstore(embeddings=embeddings)
    chat_model = ChatGoogleGenerativeAI(model=nombre_modelo, temperature=0)

    # 3 preguntas del conjunto de evaluacion con k=3, y la primera repetida con k=6
    # para comparar cuanto crecen los tokens de entrada (el costo) al subir k.
    corridas = [
        ("¿Qué pasa si el mismo examen aparece dos veces a la misma hora en una cuenta?", 3),
        ("¿Dar paracetamol dos veces en el día es un cobro duplicado?", 3),
        ("¿Quién aprueba la anulación de una prestación duplicada?", 3),
        ("¿Qué pasa si el mismo examen aparece dos veces a la misma hora en una cuenta?", 6),
    ]

    for pregunta, k in corridas:
        try:
            registro = registrar_consulta(pregunta, vectorstore, embeddings, chat_model, nombre_modelo, k=k)
        except Exception as error:
            primera_linea = str(error).splitlines()[0][:200] if str(error) else type(error).__name__
            raise SystemExit(f"Se detuvo el registro ({type(error).__name__}): {primera_linea}")
        guardar(registro)
        t = registro["tiempos_ms"]
        tok = registro["tokens"] or {}
        print(
            f"k={k}  embed={t['embed_query']:>8.1f} ms  busqueda={t['busqueda_vectorial']:>6.1f} ms  "
            f"generacion={t['generacion']:>8.1f} ms  input_tokens={tok.get('input_tokens')}  "
            f"output_tokens={tok.get('output_tokens')}  costo=${registro['costo_usd_generacion']}  {pregunta[:40]}"
        )

    print("Registros agregados a", RUTA_REGISTRO.name)
