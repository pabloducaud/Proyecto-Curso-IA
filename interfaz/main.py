# Interfaz web del detector de duplicidad: el segundo servicio de mi composicion. No guarda nada ni tiene login.
# Sirve la pagina de la carpeta frontend/ (index.html, estilos.css y app.js) con dos opciones, como el agente de mi trabajo pero en simple:
#   - Analizar cuenta medica: subo un archivo CSV con las prestaciones y veo los posibles duplicados en una tabla.
#   - Consultar hallazgos: pregunto sobre las reglas de duplicidad, con una lista de preguntas sugeridas.
# El navegador solo lee el archivo como texto; la lectura del CSV y las validaciones las hago aqui, en Python,
# y despues llamo a la API por la red de Compose.
import csv
import io
import json
import os
import re
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# dentro de la red de Compose la API se encuentra por el nombre de su servicio, nunca por localhost
API_URL = os.environ.get("API_URL", "http://api:8000")
FRONTEND = Path(__file__).resolve().parent / "frontend"
MAXIMO_LINEAS = 200
MAXIMO_CARACTERES = 200_000
app = FastAPI(title="Interfaz del detector de duplicidad")
# los archivos del frontend (estilos y logica de la pagina) se sirven tal cual desde su carpeta
app.mount("/frontend", StaticFiles(directory=FRONTEND), name="frontend")

# nombres de columna que acepto, ya en minusculas y sin tildes
COLUMNAS = {
    "nombre": "nombre",
    "prestacion": "nombre",
    "descripcion": "nombre",
    "glosa": "nombre",
    "fecha": "fecha",
    "hora": "hora",
    "cantidad": "cantidad",
    "cant": "cantidad",
}

# preguntas sugeridas: una por cada documento de reglas de corpus/
PREGUNTAS = [
    {"tema": "Misma hora", "pregunta": "¿Qué pasa si el mismo examen aparece dos veces a la misma hora en una cuenta?"},
    {"tema": "Medicamentos", "pregunta": "¿Dar paracetamol dos veces en el día es un cobro duplicado?"},
    {"tema": "Nombres equivalentes", "pregunta": "¿Cuándo dos nombres equivalentes, como electrocardiograma y ECG, son un cobro duplicado?"},
    {"tema": "Día cama", "pregunta": "¿Se puede cobrar dos veces el día cama en la misma fecha?"},
    {"tema": "Insumos", "pregunta": "¿Cuándo un guante o una jeringa repetida se revisa como posible duplicado?"},
    {"tema": "Fechas distintas", "pregunta": "¿El mismo examen hecho en dos fechas distintas es un duplicado?"},
    {"tema": "Kinesiología", "pregunta": "¿Cuánto tiempo debe pasar entre dos sesiones de kinesiología para que no sean duplicado?"},
    {"tema": "Pabellón y anestesia", "pregunta": "¿Cuántas anestesias generales se cobran en una misma cirugía?"},
    {"tema": "Bilateralidad", "pregunta": "¿Una radiografía de cada mano es un cobro duplicado?"},
    {"tema": "Niveles de riesgo", "pregunta": "¿Qué nivel de riesgo tiene un duplicado evidente?"},
    {"tema": "Causas de devolución", "pregunta": "¿Por qué las aseguradoras devuelven una cuenta médica?"},
    {"tema": "Anulación", "pregunta": "¿Quién aprueba la anulación de una prestación duplicada?"},
]

# preguntas sobre el propio chat, ya en minusculas, sin tildes ni signos
FRASES_DE_AYUDA = {
    "ayuda", "help", "hola", "que puedo preguntar", "que puedo preguntar aqui", "que puedo preguntarte",
    "que haces", "que puedes hacer", "que sabes", "que sabes hacer", "que temas conoces", "que temas cubres",
    "sobre que puedo preguntar", "como funciona", "como funciona esto", "para que sirve esto",
}
AYUDA = (
    "Respondo preguntas sobre las reglas de duplicidad de cuentas médicas, citando el documento de donde sale cada respuesta. "
    "Puedo responder sobre: " + ", ".join(p["tema"].lower() for p in PREGUNTAS) + ". "
    "Elige uno de los temas de abajo o escribe tu pregunta, por ejemplo: " + PREGUNTAS[1]["pregunta"]
)

# para cada regla que puede citar un hallazgo, la pregunta que explica esa regla
PREGUNTA_DE_REGLA = {
    "regla_misma_hora.md": PREGUNTAS[0]["pregunta"],
    "nombres_equivalentes.md": PREGUNTAS[2]["pregunta"],
    "dia_cama.md": PREGUNTAS[3]["pregunta"],
    "insumos_repetidos.md": PREGUNTAS[4]["pregunta"],
    "ventana_kinesiologia.md": PREGUNTAS[6]["pregunta"],
}

EJEMPLO_CSV = """nombre;fecha;hora;cantidad
Hemograma;01-12-2026;10:00;1
Hemograma;01-12-2026;10:00;1
Recuento sanguíneo completo;02-12-2026;;1
Hemograma;02-12-2026;;1
Día cama UCI;01-12-2026;;1
Día cama Medicina;01-12-2026;;1
Kinesiología;03-12-2026;10:00;1
Kinesiología;03-12-2026;12:00;1
Paracetamol 1 g;01-12-2026;08:00;1
Paracetamol 1 g;01-12-2026;14:00;1
Radiografía de columna;12-03-2026;;1
Radiografía de columna;13-03-2026;;1
Guantes;01-12-2026;09:00;2
Guantes;01-12-2026;09:00;2
"""


class ErrorDeArchivo(Exception):
    """El archivo no se puede leer como cuenta: el mensaje dice que corregir, sin repetir su contenido."""


def normal(texto):
    base = unicodedata.normalize("NFKD", texto).casefold().strip()
    return "".join(c for c in base if not unicodedata.combining(c))


def separador(primera_linea):
    """Excel en espanol guarda los CSV con punto y coma; otros programas, con coma."""
    return ";" if primera_linea.count(";") >= primera_linea.count(",") else ","


def fecha_valida(texto):
    if not re.fullmatch(r"\d{2}-\d{2}-\d{4}", texto):
        return False
    try:
        datetime.strptime(texto, "%d-%m-%Y")
    except ValueError:
        return False
    return True


def leer_csv(texto):
    """Convierto el texto de un CSV en la lista de prestaciones que espera la API."""
    texto = texto.lstrip("\ufeff").strip()
    if not texto:
        raise ErrorDeArchivo("El archivo está vacío.")
    if len(texto) > MAXIMO_CARACTERES:
        raise ErrorDeArchivo("El archivo es demasiado grande para una sola cuenta.")
    lineas = texto.splitlines()
    lector = csv.reader(io.StringIO(texto), delimiter=separador(lineas[0]))
    encabezado = next(lector)
    posiciones = {}
    for i, columna in enumerate(encabezado):
        clave = COLUMNAS.get(normal(columna))
        if clave and clave not in posiciones:
            posiciones[clave] = i
    # la cantidad es obligatoria: un mismo insumo con otra cantidad no es un duplicado (insumos_repetidos.md)
    faltan = [c for c in ("nombre", "fecha", "cantidad") if c not in posiciones]
    if faltan:
        raise ErrorDeArchivo(
            "La primera fila debe traer los nombres de las columnas; faltan: " + ", ".join(faltan)
            + ". Columnas que uso, en cualquier orden: nombre, fecha, hora (opcional) y cantidad."
        )
    prestaciones, problemas = [], []
    for numero, fila in enumerate(lector, start=2):
        if not any(celda.strip() for celda in fila):
            continue

        def celda(clave):
            i = posiciones.get(clave)
            return fila[i].strip() if i is not None and i < len(fila) else ""

        nombre, fecha, hora, cantidad = celda("nombre"), celda("fecha"), celda("hora"), celda("cantidad")
        if len(nombre) < 2:
            problemas.append(f"línea {numero}: falta el nombre de la prestación")
        if not fecha_valida(fecha):
            problemas.append(f"línea {numero}: la fecha debe ser real y tener el formato dd-mm-aaaa")
        if hora and not re.fullmatch(r"\d{1,2}:\d{2}", hora):
            problemas.append(f"línea {numero}: la hora debe tener el formato HH:MM")
        if not (cantidad.isdigit() and int(cantidad) >= 1):
            problemas.append(f"línea {numero}: falta la cantidad o no es un número entero mayor que cero")
        linea = {"nombre": nombre, "fecha": fecha, "cantidad": int(cantidad) if cantidad.isdigit() else 0}
        if hora:
            linea["hora"] = hora.zfill(5)
        prestaciones.append(linea)
    if problemas:
        raise ErrorDeArchivo("Revisa el archivo: " + "; ".join(problemas[:5]) + ("; y otras." if len(problemas) > 5 else "."))
    if not prestaciones:
        raise ErrorDeArchivo("El archivo no trae prestaciones debajo de la fila de títulos.")
    if len(prestaciones) > MAXIMO_LINEAS:
        raise ErrorDeArchivo(f"Una cuenta puede traer hasta {MAXIMO_LINEAS} prestaciones.")
    return prestaciones


def llamar_api(ruta, cuerpo=None):
    """Llamo a la API (POST si hay cuerpo, GET si no) y devuelvo (estado, json). Sus errores se transmiten tal cual."""
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    peticion = urllib.request.Request(API_URL + ruta, data=datos, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(peticion, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())
    except OSError:
        return 502, {"codigo": "api_no_disponible", "mensaje": "No se pudo contactar a la API."}


class Archivo(BaseModel):
    csv: str = Field(max_length=MAXIMO_CARACTERES + 1000, description="Contenido del archivo CSV, como texto.")


@app.get("/", response_class=HTMLResponse)
def inicio():
    return (FRONTEND / "index.html").read_text(encoding="utf-8")


@app.get("/salud")
def salud():
    return {"estado": "ok", "api": API_URL}


@app.get("/motor")
def motor():
    """Que motor atiende las consultas en la API: la pagina lo usa para avisar que el simulado reconoce menos temas."""
    estado, datos = llamar_api("/salud")
    if estado != 200:
        return JSONResponse(datos, status_code=estado)
    respuesta = {"motor": datos.get("motor", "desconocido")}
    # con el motor real agrego el modelo de chat, que Compose me pasa en la misma variable que a la API
    if respuesta["motor"] == "real" and os.environ.get("MODELO_CHAT"):
        respuesta["modelo"] = os.environ["MODELO_CHAT"]
    return respuesta


@app.get("/preguntas")
def preguntas():
    return PREGUNTAS


@app.get("/ejemplo.csv")
def ejemplo():
    # con BOM, para que Excel en Windows lea bien las tildes al abrirlo
    return Response(
        ("\ufeff" + EJEMPLO_CSV).encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ejemplo_cuenta.csv"'},
    )


def es_pedido_de_ayuda(texto):
    """True solo si la pregunta entera es una de estas frases: si trae algo mas, la reviso en la API como cualquier otra."""
    limpio = re.sub(r"[^a-z ]", "", normal(texto))
    return " ".join(limpio.split()) in FRASES_DE_AYUDA


@app.get("/preguntar")
def preguntar(texto: str):
    # una pregunta sobre el propio chat no esta en las reglas: la respondo aqui con los temas, sin gastar cuota de Gemini
    if es_pedido_de_ayuda(texto):
        return {"respuesta": AYUDA, "fuentes": [], "ayuda": True}
    estado, datos = llamar_api("/consulta", {"pregunta": texto})
    return JSONResponse(datos, status_code=estado)


@app.post("/analizar")
def analizar(archivo: Archivo):
    """Leo el CSV, lo envio a la API y devuelvo las prestaciones junto a los hallazgos, para mostrarlos con nombre."""
    try:
        prestaciones = leer_csv(archivo.csv)
    except ErrorDeArchivo as error:
        return JSONResponse({"codigo": "archivo_invalido", "mensaje": str(error)}, status_code=422)
    estado, datos = llamar_api("/analisis", {"prestaciones": prestaciones})
    if estado != 200:
        return JSONResponse(datos, status_code=estado)
    for hallazgo in datos["hallazgos"]:
        hallazgo["pregunta"] = PREGUNTA_DE_REGLA.get(hallazgo["regla"])
    return {"prestaciones": prestaciones, "hallazgos": datos["hallazgos"]}
