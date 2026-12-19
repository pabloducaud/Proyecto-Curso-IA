"""Genera docs/registro_ejecucion.md con la evidencia de una ejecucion completa de mi solucion.

Uso (desde la raiz, con la composicion levantada con MODO_SIMULADO=1 y el codigo ya confirmado en git):
    python -m herramientas.registrar_ejecucion

Escribe solo la zona automatica (entre AUTO:INICIO y AUTO:FIN). Lo que escriba fuera de esa zona se conserva.
Lo que una maquina puede medir no se escribe a mano; lo que requiere criterio lo escribo yo debajo de la marca de fin.
"""

import datetime
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

import httpx2

from herramientas import ejecutar_escenarios as ee
from herramientas.buscar_secretos import texto_con_secretos
from evaluacion.escenarios import ESCENARIOS
from servicio.prompts import VERSION_PROMPT

REGISTRO = Path("docs/registro_ejecucion.md")
BITACORA = Path("docs/bitacora_ajustes.md")
INICIO = "<!-- AUTO:INICIO -->"
FIN = "<!-- AUTO:FIN -->"

PARTE_MANUAL = """## Qué se observó

[COMPLETAR] Lo que viste al ejecutar y que las cifras no dicen.

## Qué no se probó

[COMPLETAR] Lo que esta ejecución no demuestra, en una o dos frases.

## Siguiente paso

[COMPLETAR] Una sola acción concreta para la próxima iteración.
"""


def comando(*args):
    # utf-8 con errors=replace: en Windows la salida de docker y de pytest no siempre decodifica con cp1252
    r = subprocess.run(args, capture_output=True, encoding="utf-8", errors="replace")
    return r.returncode, ((r.stdout or "") + (r.stderr or "")).strip()


def commit_del_codigo():
    codigo, hash_corto = comando("git", "rev-parse", "--short", "HEAD")
    if codigo != 0:
        return "sin repositorio git"
    # el propio registro cambia en cada ejecucion, asi que no cuenta como cambio del codigo
    _, cambios = comando("git", "status", "--porcelain", "--", ".", f":!{REGISTRO}")
    estado = "con cambios sin confirmar" if cambios else "sin cambios"
    return f"{hash_corto} ({estado})"


def imagenes():
    _, texto = comando("docker", "compose", "ps", "--format", "json")
    filas = [json.loads(ln) for ln in texto.splitlines() if ln.strip().startswith("{")]
    return (
        ", ".join(f"{f['Service']}: {f['Image']} ({f.get('Health') or f['State']})" for f in filas)
        or "ninguna"
    )


def pruebas():
    _, texto = comando(sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider")
    pasan = re.search(r"(\d+) passed", texto)
    fallan = re.search(r"(\d+) failed", texto)
    return int(pasan.group(1)) if pasan else 0, int(fallan.group(1)) if fallan else 0


def iteraciones():
    if not BITACORA.exists():
        return 0, 0
    filas = [
        ln
        for ln in BITACORA.read_text(encoding="utf-8").splitlines()
        if ln.startswith("| ") and ln[2].isdigit()
    ]
    conservadas = sum(1 for ln in filas if "| conservar |" in ln)
    return len(filas), conservadas


def motor_activo():
    """Le pregunto a la API que motor atiende, en lugar de suponerlo o escribirlo a mano."""
    try:
        datos = httpx2.get(ee.DESTINOS["api"] + "/salud", timeout=5).json()
    except (httpx2.HTTPError, ValueError):
        return "desconocido"
    return datos.get("motor", "desconocido")


def componentes(motor):
    """La tabla de componentes: cada pieza es 'real' o 'simulado', y lo declaro segun lo que respondio la API."""
    filas = [
        ("Interfaz web", "real", "contenedor detector-duplicidad/interfaz"),
        ("API", "real", "contenedor detector-duplicidad/api"),
    ]
    if motor == "simulado":
        filas += [
            ("Recuperación", "simulado", "BuscadorSimulado: 5 reglas en memoria (servicio/cadena.py)"),
            ("Modelo", "simulado", "ModeloSimulado, sin red ni clave"),
        ]
    elif motor == "real":
        filas += [
            ("Recuperación", "real", "BuscadorChroma sobre el índice persistido del corpus"),
            ("Modelo", "real", "Gemini mediante la API"),
        ]
    else:
        filas += [("Recuperación", "desconocido", "la API no respondió"), ("Modelo", "desconocido", "la API no respondió")]
    return filas


def zona_automatica():
    motor = motor_activo()
    resultados = ee.correr("interfaz")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    pasan, fallan = pruebas()
    hechas, conservadas = iteraciones()
    ahora = datetime.datetime.now(datetime.timezone.utc)
    lineas = [
        "## Ejecución",
        "",
        "| Campo | Valor |",
        "|---|---|",
        f"| Fecha (UTC) | {ahora:%d-%m-%Y %H:%M:%S} |",
        f"| Commit del código | {commit_del_codigo()} |",
        f"| Python | {platform.python_version()} |",
        f"| Imágenes | {imagenes()} |",
        f"| Versión del prompt | {VERSION_PROMPT} |",
        f"| Motor | {motor} |",
        "",
        "## Componentes",
        "",
        "| Componente | Modo | Detalle |",
        "|---|---|---|",
    ]
    lineas += [f"| {c} | {m} | {d} |" for c, m, d in componentes(motor)]
    lineas += [
        "",
        "## Resultados",
        "",
        f"- Escenarios: {cumplidos} de {len(resultados)} cumplidos (por la interfaz).",
        f"- Pruebas automáticas: {pasan} pasan, {fallan} fallan.",
        f"- Ajustes: {hechas} iteraciones, {conservadas} conservadas (ver docs/bitacora_ajustes.md).",
        "",
        "| Escenario | Categoría | Resultado |",
        "|---|---|---|",
    ]
    for r in resultados:
        veredicto = "pasa" if not r["motivos"] else "; ".join(r["motivos"]).replace("|", "/")
        lineas.append(f"| {r['id']} | {r['categoria']} | {veredicto} |")
    return "\n".join(lineas)


def armar(zona, previo):
    """Si el archivo ya existe y tiene las marcas, reemplazo solo la zona automatica y conservo lo manual."""
    if previo and INICIO in previo and FIN in previo:
        antes, _, resto = previo.partition(INICIO)
        _, _, despues = resto.partition(FIN)
        return f"{antes}{INICIO}\n{zona}\n{FIN}{despues}"
    return f"# Registro de ejecución\n\n{INICIO}\n{zona}\n{FIN}\n\n{PARTE_MANUAL}"


def main():
    try:
        httpx2.get(ee.DESTINOS["interfaz"] + "/salud", timeout=5)
    except httpx2.HTTPError:
        print("La solución no responde: ejecuta docker compose up -d")
        return 1
    if len(ESCENARIOS) == 0:
        print("No hay escenarios que registrar.")
        return 1
    zona = zona_automatica()
    previo = REGISTRO.read_text(encoding="utf-8") if REGISTRO.exists() else ""
    texto = armar(zona, previo)
    if texto_con_secretos(texto):
        print("El registro tiene forma de secreto: no se escribió.")
        return 1
    REGISTRO.parent.mkdir(parents=True, exist_ok=True)
    REGISTRO.write_text(texto, encoding="utf-8")
    print(f"Registro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
