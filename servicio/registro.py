# Registro de cada peticion en logs/consultas.jsonl: una linea por peticion, con la fecha, el estado, la latencia de
# cada etapa, los tokens y el costo estimado. Nunca escribo el texto de la pregunta ni el de la respuesta: guardo su
# longitud y una huella, porque una consulta podria traer datos de pacientes (RNF-02).
import hashlib
import json
import logging
import os
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger("servicio")

# USD por 1.000.000 de tokens (ai.google.dev/gemini-api/docs/pricing, oct 2026), los mismos de
# docs/decision-arquitectura.md. El costo cubre la generacion; no incluye el embedding de la pregunta.
PRECIOS = {
    "gemini-3.6-flash": {"entrada": 0.75, "salida": 3.75},
    "gemini-3.1-flash-lite": {"entrada": 0.25, "salida": 1.50},
}
RUTA_POR_OMISION = "logs/consultas.jsonl"


def ruta_de_logs():
    # la leo cada vez, no al importar: asi las pruebas pueden apuntarla a una carpeta temporal
    return Path(os.getenv("RUTA_LOGS", RUTA_POR_OMISION))


def huella(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def estimar_tokens(texto):
    """Aproximacion de 4 caracteres por token. Solo la uso con el motor simulado, que no devuelve el uso real."""
    return max(1, len(texto) // 4)


def costo_estimado(modelo, tokens_entrada, tokens_salida):
    """USD de la generacion, o None si no conozco el precio del modelo."""
    precio = PRECIOS.get(modelo)
    if precio is None:
        return None
    return round((tokens_entrada * precio["entrada"] + tokens_salida * precio["salida"]) / 1_000_000, 8)


@contextmanager
def etapa(etapas, nombre):
    """Mido cuanto tarda una etapa y lo dejo en el diccionario, aunque la etapa falle."""
    inicio = time.perf_counter()
    try:
        yield
    finally:
        etapas[nombre] = round((time.perf_counter() - inicio) * 1000, 2)


def ahora():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def escribir(linea):
    """Agrego una linea. Si no puedo escribir, aviso en el registro del servidor y la peticion sigue."""
    try:
        ruta = ruta_de_logs()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with ruta.open("a", encoding="utf-8") as archivo:
            archivo.write(json.dumps(linea, ensure_ascii=True) + "\n")
    except OSError as error:
        logger.warning("no se pudo escribir el registro de consultas: %s", type(error).__name__)
