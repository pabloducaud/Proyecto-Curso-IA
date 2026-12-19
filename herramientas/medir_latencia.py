# Mido la latencia del endpoint de consulta (RNF-01, CA-08): en al menos 9 de 10 consultas de prueba debe responder en
# menos de 8 segundos.
#
# Uso:
#     python -m herramientas.medir_latencia                    # con el motor simulado, en memoria y sin clave (solo prueba la herramienta)
#     python -m herramientas.medir_latencia --real --escribir  # con Gemini y mi indice: gasta unas 9 llamadas al modelo
#     python -m herramientas.medir_latencia --comprobar        # revisa que docs/medicion_latencia.md sea coherente y cumpla
# Se ejecuta desde la raiz del repositorio. Solo la medicion con el motor real es evidencia de RNF-01: el motor simulado
# responde en milisegundos y no dice nada de Gemini. El servicio se calienta antes de medir, igual que al arrancar.
import json
import os
import re
import statistics
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

DOCUMENTO = Path("docs/medicion_latencia.md")
LIMITE_MS = 8000
MINIMO = 9
# diez preguntas de prueba, ficticias: seis las cubre el corpus con una regla clara, tres son de otros temas o
# de varios temas a la vez, y una no tiene nada que ver con las reglas
PREGUNTAS = [
    "Dar paracetamol dos veces en el dia es un cobro duplicado?",
    "Hemograma y recuento sanguineo completo son la misma prestacion?",
    "Cuando un guante o una jeringa repetida se revisa como posible duplicado?",
    "Se pueden cobrar dos dias cama la misma fecha?",
    "Que nivel de riesgo tiene un duplicado evidente?",
    "Un electrocardiograma y un ECG se consideran la misma prestacion?",
    "Cuanto tiempo debe pasar entre dos sesiones de kinesiologia para que no sean duplicado?",
    "Cuantas anestesias generales se cobran en una misma cirugia?",
    "El mismo examen hecho en dos fechas distintas es un duplicado?",
    "Cual es la capital de Francia?",
]


def cumple(milisegundos):
    return sum(1 for m in milisegundos if m < LIMITE_MS) >= MINIMO


def medir(cliente, preguntas=PREGUNTAS):
    """Envio cada pregunta y devuelvo [{'ms', 'http'}] con el tiempo de pared de cada respuesta."""
    mediciones = []
    for pregunta in preguntas:
        inicio = time.perf_counter()
        r = cliente.post("/consulta", json={"pregunta": pregunta})
        mediciones.append({"ms": round((time.perf_counter() - inicio) * 1000), "http": r.status_code})
    return mediciones


def leer_lineas(ruta):
    return [json.loads(x) for x in ruta.read_text(encoding="utf-8").splitlines()] if ruta.is_file() else []


def etapa_mas_lenta(linea):
    etapas = {k: v for k, v in linea["latencia_ms"].items() if k != "total"}
    return max(etapas, key=etapas.get) if etapas else "-"


def documento(mediciones, lineas, modelo):
    ms = [m["ms"] for m in mediciones]
    dentro = sum(1 for m in ms if m < LIMITE_MS)
    resultado = "cumple" if cumple(ms) else "no cumple"
    costo = sum(x["costo_usd"] or 0 for x in lineas)
    texto = [
        "# Medición de latencia (RNF-01)",
        "",
        f"Fecha: {date.today().strftime('%d-%m-%Y')}",
        f"Motor: real ({modelo}, índice Chroma)",
        f"Límite: {LIMITE_MS // 1000} segundos; se piden al menos {MINIMO} de {len(ms)} consultas por debajo.",
        f"Resultado: {resultado} ({dentro} de {len(ms)} por debajo de {LIMITE_MS // 1000} s)",
        f"Mediana: {int(statistics.median(ms))} ms. Máxima: {max(ms)} ms.",
        f"Costo estimado de las {len(ms)} consultas: {costo:.6f} USD (solo la generación, sin el embedding de la pregunta).",
        "",
        "Cómo se midió: el servicio se calentó antes (como al arrancar) y cada pregunta se envió una vez a `/consulta`, "
        "en memoria, con el motor real. El tiempo es el de pared de cada respuesta. Se repite con "
        "`python -m herramientas.medir_latencia --real --escribir`, que gasta cerca de 9 llamadas a Gemini.",
        "",
        "| N | Pregunta | HTTP | Latencia (ms) | Etapa más lenta | Tokens de entrada | Tokens de salida | Costo (USD) |",
        "|---|----------|------|---------------|-----------------|-------------------|------------------|-------------|",
    ]
    for n, (pregunta, m, linea) in enumerate(zip(PREGUNTAS, mediciones, lineas), start=1):
        costo_linea = linea["costo_usd"] if linea["costo_usd"] is not None else 0
        texto.append(
            f"| {n} | {pregunta} | {m['http']} | {m['ms']} | {etapa_mas_lenta(linea)} | {linea['tokens_entrada']} "
            f"| {linea['tokens_salida']} | {costo_linea:.6f} |"
        )
    return "\n".join(texto) + "\n"


def leer_documento():
    texto = DOCUMENTO.read_bytes().decode("utf-8").replace("\r\n", "\n")
    filas = re.findall(r"^\| (\d+) \| (.+?) \| (\d+) \| (\d+) \| ", texto, re.M)
    return texto, [(int(http), int(ms)) for _, _, http, ms in filas]


def comprobar():
    """El documento debe ser del motor real, tener 10 mediciones y decir lo mismo que sus propios numeros."""
    if not DOCUMENTO.is_file():
        print(f"no existe {DOCUMENTO}: ejecuta python -m herramientas.medir_latencia --real --escribir")
        return 1
    texto, filas = leer_documento()
    problemas = []
    if "Motor: real" not in texto:
        problemas.append("la medicion no es del motor real")
    if len(filas) != len(PREGUNTAS):
        problemas.append(f"hay {len(filas)} mediciones y se piden {len(PREGUNTAS)}")
    if any(http != 200 for http, _ in filas):
        problemas.append("alguna consulta no respondio 200")
    ms = [m for _, m in filas]
    dicho = re.search(r"^Resultado: (cumple|no cumple)", texto, re.M)
    real = "cumple" if filas and cumple(ms) else "no cumple"
    if not dicho or dicho.group(1) != real:
        problemas.append(f"el documento dice {dicho.group(1) if dicho else 'nada'} y sus numeros dan {real}")
    for p in problemas:
        print("FALLA " + p)
    if problemas:
        return 1
    dentro = sum(1 for m in ms if m < LIMITE_MS)
    print(f"{DOCUMENTO} es coherente: {dentro} de {len(ms)} consultas por debajo de {LIMITE_MS // 1000} s")
    if real != "cumple":
        print("FALLA RNF-01: la medicion no cumple el limite")
        return 1
    print("1 de 1 comprobaciones cumplidas")
    return 0


def correr(real, escribir):
    carpeta = tempfile.mkdtemp(prefix="latencia_")
    os.environ["RUTA_LOGS"] = os.path.join(carpeta, "consultas.jsonl")
    os.environ["MODO_SIMULADO"] = "0" if real else "1"
    from fastapi.testclient import TestClient

    from servicio import config, logica
    from servicio.main import app

    if real and not config.modelo_configurado():
        print("falta GEMINI_API_KEY: la medicion real necesita la clave en el entorno o en .env")
        return 2
    # con "with" el cliente ejecuta el arranque del servicio, que calienta el motor real
    with TestClient(app, raise_server_exceptions=False) as cliente:
        mediciones = medir(cliente)
    lineas = leer_lineas(Path(os.environ["RUTA_LOGS"]))
    for n, (m, linea) in enumerate(zip(mediciones, lineas), start=1):
        print(f"{n:>2} HTTP {m['http']} {m['ms']:>6} ms  {linea['estado']:<16} tokens {linea['tokens_entrada']}/{linea['tokens_salida']}")
    ms = [m["ms"] for m in mediciones]
    dentro = sum(1 for m in ms if m < LIMITE_MS)
    print(f"\n{dentro} de {len(ms)} consultas por debajo de {LIMITE_MS // 1000} s: {'cumple' if cumple(ms) else 'no cumple'}")
    if any(m["http"] != 200 for m in mediciones):
        print("alguna consulta no respondio 200: la medicion no es valida y no se escribe")
        return 1
    if not real:
        print("motor simulado: solo prueba la herramienta; no es evidencia de RNF-01")
        return 0 if cumple(ms) else 1
    if escribir:
        DOCUMENTO.write_bytes(documento(mediciones, lineas, logica.MODELO).encode("utf-8"))
        print(f"escrito {DOCUMENTO}")
    return 0 if cumple(ms) else 1


def main(argumentos):
    if "--comprobar" in argumentos:
        return comprobar()
    return correr("--real" in argumentos, "--escribir" in argumentos)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
