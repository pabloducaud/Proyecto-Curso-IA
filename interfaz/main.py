# Interfaz minima: una pagina con un campo de texto que consulta a la API por la red de Compose.
# Es el segundo servicio de mi composicion. No guarda nada ni tiene login.
import json
import os
import urllib.error
import urllib.request

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

# dentro de la red de Compose la API se encuentra por el nombre de su servicio, nunca por localhost
API_URL = os.environ.get("API_URL", "http://api:8000")
app = FastAPI(title="Interfaz del detector de duplicidad")

PAGINA = """<!doctype html>
<meta charset="utf-8">
<title>Detector de duplicidad de prestaciones</title>
<h1>Detector de duplicidad de prestaciones</h1>
<p>Pregunta sobre las reglas de duplicidad en cuentas médicas.</p>
<input id="q" size="60" placeholder="¿Dar paracetamol dos veces en el día es un cobro duplicado?">
<button onclick="preguntar()">Preguntar</button>
<pre id="r"></pre>
<script>
async function preguntar() {
  const q = encodeURIComponent(document.getElementById("q").value);
  const r = await fetch("/preguntar?texto=" + q);
  document.getElementById("r").textContent = JSON.stringify(await r.json(), null, 2);
}
</script>"""


@app.get("/", response_class=HTMLResponse)
def inicio():
    return PAGINA


@app.get("/salud")
def salud():
    return {"estado": "ok", "api": API_URL}


@app.get("/preguntar")
def preguntar(texto: str):
    datos = json.dumps({"pregunta": texto}).encode()
    peticion = urllib.request.Request(
        API_URL + "/consulta",
        data=datos,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(peticion, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        # los errores de la API (400, 422, 503) se transmiten tal cual
        return JSONResponse(json.loads(e.read()), status_code=e.code)
    except OSError:
        return JSONResponse(
            {"codigo": "api_no_disponible", "mensaje": "No se pudo contactar a la API."},
            status_code=502,
        )
