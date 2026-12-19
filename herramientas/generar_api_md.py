# Genero docs/api.md ejecutando cada ejemplo contra mi aplicacion.
#
# Uso:
#     python -m herramientas.generar_api_md              # escribe docs/api.md
#     python -m herramientas.generar_api_md --comprobar  # falla si docs/api.md no esta al dia
# Se ejecuta desde la raiz del repositorio. Lo que sale del contrato (rutas, campos, reglas, estados) lo leo de
# OpenAPI; lo que no esta ahi (ejemplos, significado de /salud, reglas del analisis) viene de evaluacion/ejemplos_api.py.
# Todos los ejemplos corren con el mismo entorno (ENTORNO_BASE), para que el documento no dependa de mi equipo.
import contextlib
import json
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from evaluacion.ejemplos_api import CODIGOS_ERROR, EJEMPLOS, ENTORNO_BASE, REGLAS_ANALISIS, SALUD_CAMPOS
from servicio import cadena
from servicio.main import app

SALIDA = Path("docs/api.md")
BASE = "http://127.0.0.1:8000"
CORRECTA = "Respuesta correcta."


@contextlib.contextmanager
def con_entorno(entorno):
    """Fijo variables de entorno (None = quitarlas) y las restauro al salir."""
    antes = {n: os.environ.get(n) for n in entorno}
    for nombre, valor in entorno.items():
        if valor is None:
            os.environ.pop(nombre, None)
        else:
            os.environ[nombre] = valor
    try:
        yield
    finally:
        for nombre, valor in antes.items():
            if valor is None:
                os.environ.pop(nombre, None)
            else:
                os.environ[nombre] = valor


def celda(texto):
    return str(texto).replace("|", "/").replace("\n", " ")


def regla(esquema):
    """Resumo las restricciones de un campo en una frase corta."""
    partes = []
    if "minLength" in esquema and "maxLength" in esquema:
        partes.append(f"{esquema['minLength']} a {esquema['maxLength']} caracteres")
    if "minItems" in esquema and "maxItems" in esquema:
        partes.append(f"{esquema['minItems']} a {esquema['maxItems']} elementos")
    if "minimum" in esquema and "maximum" in esquema:
        partes.append(f"de {int(esquema['minimum'])} a {int(esquema['maximum'])}")
    if "pattern" in esquema:
        partes.append(f"formato `{esquema['pattern']}`")
    if any(x.get("format") == "time" for x in esquema.get("anyOf", [])):
        partes.append("formato HH:MM, opcional")
    if "default" in esquema:
        partes.append(f"por omision {esquema['default']}")
    return ", ".join(partes) or "sin restriccion"


def nombre_de(ref):
    return ref.rsplit("/", 1)[1]


def tabla_campos(spec, nombre):
    """Tabla de los campos de un esquema, y los nombres de los esquemas anidados que usa."""
    esquema = spec["components"]["schemas"][nombre]
    obligatorios = set(esquema.get("required", []))
    lineas = ["| Campo | Obligatorio | Regla | Descripcion |", "|-------|-------------|-------|-------------|"]
    anidados = []
    for campo, e in esquema["properties"].items():
        lineas.append(
            f"| `{campo}` | {'si' if campo in obligatorios else 'no'} | {celda(regla(e))} | {celda(e.get('description', ''))} |"
        )
        item = e.get("items", {})
        if "$ref" in item:
            anidados.append((campo, nombre_de(item["$ref"])))
    return lineas, anidados


def curl(ej):
    orden = f"curl -s {BASE}{ej['ruta']}"
    if "json" in ej:
        cuerpo = json.dumps(ej["json"], ensure_ascii=False)
        orden = (
            f"curl -s -X {ej['metodo']} {BASE}{ej['ruta']} \\\n"
            '  -H "Content-Type: application/json" \\\n'
            f"  -d '{cuerpo}'"
        )
    return orden


def python_de(ej):
    """El mismo ejemplo como una linea de Python: funciona en cualquier terminal, tambien en PowerShell."""
    url = f"{BASE}{ej['ruta']}"
    if "json" in ej:
        llamada = f"httpx2.post('{url}', json={ej['json']!r})"
    else:
        llamada = f"httpx2.get('{url}')"
    return f'python -c "import httpx2; r = {llamada}; print(r.status_code, r.json())"'


def condicion(ej):
    """Frase que dice con que variables se obtiene el ejemplo, si no es el entorno base."""
    partes = [
        f"sin `{n}`" if v is None else f"con `{n}={v}`"
        for n, v in ej.get("entorno", {}).items()
    ]
    if not partes:
        return None
    return f"Se obtiene arrancando el servicio {' y '.join(partes)}."


def ejecutar(cliente, ej):
    with con_entorno({**ENTORNO_BASE, **ej.get("entorno", {})}):
        r = cliente.request(ej["metodo"], ej["ruta"], json=ej.get("json"))
    return r.status_code, r.json()


def ruta_de(ruta_ejemplo):
    """Las rutas de los ejemplos coinciden con las del contrato: no hay parametros de ruta en esta API."""
    return ruta_ejemplo


def seccion_ejemplo(cliente, ej):
    estado, cuerpo = ejecutar(cliente, ej)
    lineas = [f"#### {ej['id']}. {ej['titulo']}", ""]
    frase = condicion(ej)
    if frase:
        lineas += [frase, ""]
    lineas += ["```", curl(ej), "```", "", "En Windows PowerShell, o si prefieres Python:", "", "```", python_de(ej), "```", ""]
    lineas += [f"Respuesta: estado **{estado}**.", "", "```json", json.dumps(cuerpo, ensure_ascii=False, indent=2), "```", ""]
    return lineas


def extras(spec, ruta):
    """Tablas que el contrato no tiene y quien usa la API necesita."""
    if ruta == "/salud":
        lineas = ["**Campos de la respuesta**", "", "| Campo | Significado |", "|-------|-------------|"]
        lineas += [f"| `{n}` | {celda(t)} |" for n, t in SALUD_CAMPOS.items()]
        return lineas + [""]
    if ruta == "/consulta":
        lineas = ["**Que temas reconoce el motor simulado**", ""]
        lineas += ["El motor simulado busca palabras clave, sin distinguir mayusculas ni tildes. Una pregunta sin ninguna de ellas, o escrita en otro idioma, recibe `No encuentro`.", ""]
        lineas += ["| Documento | Palabras que lo activan |", "|-----------|-------------------------|"]
        lineas += [f"| `{r['fuente']}` | {celda(', '.join(r['palabras']))} |" for r in cadena.REGLAS]
        lineas += ["", "El motor real busca por significado en el indice Chroma, con una relevancia minima de 0.5, y no depende de estas palabras; con otros idiomas o sinonimos no se ha medido.", ""]
        return lineas
    if ruta == "/analisis":
        lineas = ["**Que reglas aplica el analisis**", "", "Cada hallazgo cita el documento de `corpus/` en que se apoya.", ""]
        lineas += ["| Documento | Nivel de riesgo | Cuando |", "|-----------|-----------------|--------|"]
        lineas += [f"| `{d}` | {n} | {celda(t)} |" for d, n, t in REGLAS_ANALISIS]
        return lineas + ["", "Los hallazgos salen con el riesgo alto primero; `items` son las posiciones de las lineas, desde 1.", ""]
    return []


def seccion_operacion(cliente, spec, metodo, ruta, op):
    lineas = [f"## {metodo.upper()} {ruta}", "", op["summary"] + ".", ""]
    if op.get("description"):
        lineas += [op["description"], ""]
    if "requestBody" in op:
        ref = op["requestBody"]["content"]["application/json"]["schema"]["$ref"]
        tabla, anidados = tabla_campos(spec, nombre_de(ref))
        lineas += ["**Cuerpo (JSON)**", ""] + tabla + [""]
        for campo, esquema in anidados:
            sub, _ = tabla_campos(spec, esquema)
            lineas += [f"**Cada elemento de `{campo}`**", ""] + sub + [""]
    ok = op["responses"].get("200", {}).get("content", {}).get("application/json", {}).get("schema", {})
    if "$ref" in ok:
        tabla, anidados = tabla_campos(spec, nombre_de(ok["$ref"]))
        lineas += ["**Campos de la respuesta**", ""] + tabla + [""]
        for campo, esquema in anidados:
            sub, _ = tabla_campos(spec, esquema)
            lineas += [f"**Cada elemento de `{campo}`**", ""] + sub + [""]
    lineas += extras(spec, ruta)
    lineas += ["**Respuestas**", "", "| Estado | Significado |", "|--------|-------------|"]
    for codigo, r in op["responses"].items():
        texto = CORRECTA if codigo == "200" else r["description"]
        lineas.append(f"| {codigo} | {celda(texto)} |")
    lineas += ["", "**Ejemplos**", ""]
    for ej in EJEMPLOS:
        if ej["metodo"] == metodo.upper() and ruta_de(ej["ruta"]) == ruta:
            lineas += seccion_ejemplo(cliente, ej)
    return lineas


def seccion_errores(spec):
    tabla, _ = tabla_campos(spec, "ErrorRespuesta")
    lineas = ["## Formato de los errores", "", "Todos los errores tienen la misma forma y no repiten lo que envio la persona:", ""]
    lineas += tabla + ["", "Codigos estables, pensados para comparar desde un programa:", ""]
    lineas += ["| Codigo | Estado | Cuando |", "|--------|--------|--------|"]
    lineas += [f"| `{c}` | {e} | {celda(t)} |" for c, e, t in CODIGOS_ERROR]
    return lineas + [""]


def sin_ejemplos(spec):
    """Operaciones del servicio que ningun ejemplo ilustra."""
    cubiertas = {(ej["metodo"], ruta_de(ej["ruta"])) for ej in EJEMPLOS}
    return [
        f"{metodo.upper()} {ruta}"
        for ruta, metodos in spec["paths"].items()
        for metodo in metodos
        if (metodo.upper(), ruta) not in cubiertas
    ]


def documento():
    cliente = TestClient(app, raise_server_exceptions=False)
    spec = app.openapi()
    lineas = [
        "# Referencia de la API",
        "",
        "Generado por `herramientas/generar_api_md.py`: cada respuesta es la que el servicio devuelve. No se edita a mano.",
        "Los ejemplos se obtienen con el motor simulado (`MODO_SIMULADO=1`), sin clave y con `ENTORNO=desarrollo`, "
        "salvo los que dicen otra cosa.",
        "",
        "Los bloques de curl funcionan en macOS, Linux y Git Bash. En Windows PowerShell, `curl` es otro comando y "
        "fallan: usa el bloque de Python que va debajo de cada uno.",
        "",
        f"Direccion base: {BASE}",
        "",
    ]
    for ruta, metodos in spec["paths"].items():
        for metodo, op in metodos.items():
            lineas += seccion_operacion(cliente, spec, metodo, ruta, op)
    lineas += seccion_errores(spec)
    return "\n".join(lineas)


def leer(ruta):
    return ruta.read_bytes().decode("utf-8").replace("\r\n", "\n")


def main(argumentos):
    faltan = sin_ejemplos(app.openapi())
    if faltan:
        print("sin ejemplos: " + ", ".join(faltan))
        return 1
    texto = documento()
    if "--comprobar" in argumentos:
        if not SALIDA.is_file() or leer(SALIDA) != texto:
            print(f"{SALIDA} esta desactualizado: ejecuta python -m herramientas.generar_api_md")
            return 1
        print(f"{SALIDA} esta al dia con el servicio")
        return 0
    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_bytes(texto.encode("utf-8"))
    print(f"escrito {SALIDA}: {len(EJEMPLOS)} ejemplos ejecutados")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
