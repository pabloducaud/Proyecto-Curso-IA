# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Ensayo real del limite de uso de la API gratuita y de como responde mi cliente.
# Uso (desde la raiz):  python -m src.ensayo_rate_limit [modelo] [maximo_de_peticiones]
# Mando peticiones minimas seguidas hasta recibir el primer 429 (o llegar al maximo), y despues pruebo
# mi con_reintento contra ese limite. Solo guardo datos reales en docs/registro_rate_limit.md.
# Por defecto uso un modelo distinto al del servicio, para no gastar la cuota diaria del servicio.
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

from . import consumir_gemini as gemini
from .cliente import con_reintento

RAIZ = Path(__file__).resolve().parents[1]
RUTA_REGISTRO = RAIZ / "docs" / "registro_rate_limit.md"
MODELO_ENSAYO = "gemini-3.1-flash-lite"
MAXIMO_POR_DEFECTO = 25


def mandar_una(url, body):
    """Una peticion directa para ver el codigo HTTP real. Nunca guardo la url: lleva la clave."""
    inicio = time.perf_counter()
    try:
        respuesta = requests.post(url, json=body, timeout=30)
    except requests.exceptions.RequestException as error:
        return {"codigo": type(error).__name__, "ms": round((time.perf_counter() - inicio) * 1000), "estado": "", "retry_after": None}
    ms = round((time.perf_counter() - inicio) * 1000)
    estado = ""
    if respuesta.status_code != 200:
        try:
            estado = respuesta.json().get("error", {}).get("status", "")
        except ValueError:
            estado = ""
    return {"codigo": respuesta.status_code, "ms": ms, "estado": estado,
            "retry_after": respuesta.headers.get("Retry-After")}


def ensayar_reintentos(url, body):
    """Mido lo que hace mi con_reintento (3 intentos, espera 2 s base) cuando el limite sigue activo."""
    inicio = time.perf_counter()
    try:
        con_reintento(lambda: gemini.enviar_peticion(url, body), intentos=3, espera_base=2)
        return "respondio", round(time.perf_counter() - inicio, 1), ""
    except TimeoutError as error:
        return "agoto los intentos (TimeoutError)", round(time.perf_counter() - inicio, 1), str(error)


def bloque_corrida(modelo, maximo, filas, reintento, fecha):
    """Texto de una corrida. Tabla completa solo para las peticiones que no fueron 200
    y para las primeras y ultimas; el resto lo resumo con minimo, mediana y maximo."""
    ok = sum(1 for f in filas if f["codigo"] == 200)
    primer_429 = next((i for i, f in enumerate(filas, start=1) if f["codigo"] == 429), None)
    tiempos = [f["ms"] for f in filas]
    lineas = [
        f"## Corrida del {fecha}", "",
        f"- Modelo ensayado: {modelo} (API gratuita de Gemini)",
        f"- Peticiones enviadas: {len(filas)} (maximo permitido en el ensayo: {maximo})",
        f"- Respuestas 200: {ok}",
        f"- Primer 429: {'peticion numero ' + str(primer_429) if primer_429 else 'no ocurrio dentro del maximo'}",
        f"- Latencia por peticion (ms): minimo {min(tiempos)}, mediana {round(statistics.median(tiempos))}, maximo {max(tiempos)}",
        "", "| N | Codigo | Estado | Retry-After | Latencia (ms) |", "|---|---|---|---|---|",
    ]
    for i, f in enumerate(filas, start=1):
        if i <= 3 or i > len(filas) - 3 or f["codigo"] != 200:
            lineas.append(f"| {i} | {f['codigo']} | {f['estado'] or '-'} | {f['retry_after'] or '-'} | {f['ms']} |")
    if len(filas) > 6:
        lineas.append("| ... | solo muestro las 3 primeras, las 3 ultimas y toda peticion que no fue 200 | | | |")
    lineas += ["", "Mi cliente frente al limite (con_reintento, 3 intentos, espera base 2 s):"]
    if reintento:
        resultado, segundos, mensaje = reintento
        lineas += [f"- Resultado: {resultado}", f"- Tiempo total: {segundos} s",
                   f"- Mensaje que recibe quien llama: {mensaje or '-'}"]
    else:
        lineas.append("- No se ejecuto: el limite no se alcanzo, asi que no hay nada que medir.")
    return lineas


def guardar(modelo, maximo, filas, reintento, fecha=None):
    fecha = fecha or datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    bloque = bloque_corrida(modelo, maximo, filas, reintento, fecha)
    RUTA_REGISTRO.parent.mkdir(exist_ok=True)
    # Cada corrida se agrega al final: asi conservo los datos reales de todos los ensayos.
    if not RUTA_REGISTRO.exists():
        RUTA_REGISTRO.write_text("# Registro de ensayo de rate limit\n\n", encoding="utf-8")
    with open(RUTA_REGISTRO, "a", encoding="utf-8") as archivo:
        archivo.write("\n".join(bloque) + "\n\n")


if __name__ == "__main__":
    modelo = sys.argv[1] if len(sys.argv) > 1 else MODELO_ENSAYO
    maximo = int(sys.argv[2]) if len(sys.argv) > 2 else MAXIMO_POR_DEFECTO
    url, body = gemini.armar_peticion(modelo, "Responde solo con la palabra: ok", "Responde en una palabra.")

    filas = []
    for n in range(1, maximo + 1):
        fila = mandar_una(url, body)
        filas.append(fila)
        print(f"{n:>2}: codigo={fila['codigo']} estado={fila['estado'] or '-'} {fila['ms']} ms")
        if fila["codigo"] != 200:
            break

    reintento = None
    if filas[-1]["codigo"] == 429:
        print("Limite alcanzado. Pruebo mi con_reintento contra el limite...")
        reintento = ensayar_reintentos(url, body)
        print("con_reintento:", reintento)

    guardar(modelo, maximo, filas, reintento)
    print("Registro guardado en", RUTA_REGISTRO.relative_to(RAIZ))
