# Sigo mi README al pie de la letra sobre un clon limpio.
#
# Uso:
#     python -m herramientas.probar_en_frio            # clona el ultimo commit
#     python -m herramientas.probar_en_frio --arbol    # copia lo que git incluiria hoy (para probar antes de confirmar)
# Se ejecuta desde la raiz del repositorio. Sin --arbol solo llega al clon lo que esta en un commit.
# Los comandos salen del README del clon, no de una lista aparte. Dos adaptaciones, ambas dichas aqui:
#   - el paso de configuracion usa el comando de copia que el README da para tu sistema operativo;
#   - arranco con MODO_SIMULADO=1 y sin claves en el entorno, que es lo que haria una persona sin clave
#     al editar su .env, para que la prueba no dependa de Gemini ni de una cuenta.
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import urllib.request
from pathlib import Path

from verificacion.verificar_readme import README, candidatos, cuerpo_de

WINDOWS = os.name == "nt"
PUERTO = 8000
PREGUNTA = "Dar paracetamol dos veces en el dia es un cobro duplicado?"
FUENTE = "medicamentos_dosis.md"


def lineas_de_codigo(texto, clave, contiene=None):
    """Lineas del primer bloque de codigo de la seccion `clave` (el que contiene `contiene`, si se pide)."""
    cuerpo = cuerpo_de(texto, clave)
    for bloque in cuerpo.split("```")[1::2]:
        lineas = [ln.strip() for ln in bloque.splitlines()[1:]]
        lineas = [ln for ln in lineas if ln and not ln.startswith("#")]
        if contiene is None or any(contiene in ln for ln in lineas):
            return lineas
    return []


def comando_de_copia(texto):
    """El comando que el README da para copiar .env.example en este sistema operativo."""
    for c in candidatos(cuerpo_de(texto, "configuracion")):
        if WINDOWS and c.startswith("Copy-Item"):
            return c
        if not WINDOWS and c.startswith("cp "):
            return c
    return None


def ejecutar(orden, carpeta, entorno):
    if WINDOWS and orden.startswith("Copy-Item"):
        orden = f'powershell -NoProfile -Command "{orden}"'
    r = subprocess.run(
        orden, shell=True, cwd=carpeta, env=entorno, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    salida = [ln for ln in (r.stdout + r.stderr).splitlines() if ln.strip()]
    return r.returncode, (salida[-1][:110] if salida else "")


def carpeta_scripts(venv):
    """Donde el entorno virtual deja pip y python."""
    return venv / ("Scripts" if WINDOWS else "bin")


def detener(proceso):
    """Cierra el servicio y todo lo que arranco."""
    if WINDOWS:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proceso.pid)], capture_output=True)
    else:
        proceso.terminate()
    proceso.wait()


def puerto_libre():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", PUERTO)) != 0


def pedir(ruta, cuerpo=None):
    datos = json.dumps(cuerpo).encode() if cuerpo else None
    peticion = urllib.request.Request(
        f"http://127.0.0.1:{PUERTO}{ruta}", data=datos, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(peticion, timeout=10) as r:
        return json.load(r)


def esperar_salud():
    for _ in range(60):
        try:
            return pedir("/salud")
        except OSError:
            time.sleep(0.5)
    return None


def paso(resultados, id_, nombre, ok, evidencia):
    resultados.append((id_, nombre, ok, evidencia))
    marca = "PASA " if ok else "FALLA"
    print(textwrap.fill(f"{marca} {id_} {nombre} -> {evidencia}", 70, subsequent_indent="      "), flush=True)
    return ok


def archivos_del_arbol():
    r = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return [f for f in r.stdout.splitlines() if f and Path(f).is_file()]


def preparar(clon, arbol):
    """Dejo el proyecto en `clon` y devuelvo (ok, cuantos archivos, de donde)."""
    if arbol:
        archivos = archivos_del_arbol()
        for f in archivos:
            destino = clon / f
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, destino)
        return bool(archivos), len(archivos), "llegan desde el arbol de trabajo (sin confirmar)"
    r = subprocess.run(
        ["git", "clone", "--quiet", ".", str(clon)], capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    archivos = subprocess.run(
        ["git", "ls-files"], cwd=clon, capture_output=True, text=True, encoding="utf-8", errors="replace"
    ).stdout.split()
    return r.returncode == 0 and bool(archivos), len(archivos), "llegan desde git"


def recorrido(resultados, arbol):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        clon = Path(tmp) / "proyecto"
        clon.mkdir()
        ok, cuantos, origen = preparar(clon, arbol)
        if not paso(resultados, "FRIO-1", "clon limpio", ok, f"{cuantos} archivos {origen}"):
            return
        texto = (clon / README).read_text(encoding="utf-8")
        entorno = dict(os.environ)
        entorno["PATH"] = f"{carpeta_scripts(clon / '.venv')}{os.pathsep}" + entorno["PATH"]
        for variable in ("PYTHONPATH", "VIRTUAL_ENV", "GEMINI_API_KEY", "GOOGLE_API_KEY"):
            entorno.pop(variable, None)
        entorno["PYTHONUTF8"] = "1"
        entorno["MODO_SIMULADO"] = "1"
        pasos = [ln for ln in lineas_de_codigo(texto, "instalacion") if not ln.startswith(("source", ".venv\\"))]
        copia = comando_de_copia(texto)
        if copia:
            pasos.append(copia)
        if not pasos:
            paso(resultados, "FRIO-2", "instalacion", False, "el README no trae comandos de instalacion")
            return
        for orden in pasos:
            codigo, ultima = ejecutar(orden, clon, entorno)
            if codigo != 0:
                paso(resultados, "FRIO-2", "instalacion", False, f"{orden!r} termina con {codigo}: {ultima}")
                return
        paso(resultados, "FRIO-2", "instalacion", True, f"{len(pasos)} comandos del README terminaron bien")
        codigo, ultima = ejecutar("python -m pytest -q", clon, entorno)
        paso(resultados, "FRIO-3", "pruebas", codigo == 0, ultima)
        arranque = lineas_de_codigo(texto, "arrancar", "uvicorn")
        if not arranque:
            paso(resultados, "FRIO-4", "arranque", False, "el README no dice como arrancar sin Docker")
            return
        if not puerto_libre():
            paso(resultados, "FRIO-4", "arranque", False, f"el puerto {PUERTO} esta ocupado; detiene lo que lo usa")
            return
        orden = arranque[0] if WINDOWS else "exec " + arranque[0]
        servidor = subprocess.Popen(
            orden, shell=True, cwd=clon, env=entorno, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        try:
            salud = esperar_salud()
            paso(resultados, "FRIO-4", "arranque", salud is not None,
                 f"/salud responde {salud}" if salud else "el servicio no respondio en 30 segundos")
            if salud:
                try:
                    r = pedir("/consulta", {"pregunta": PREGUNTA})
                    ok = FUENTE in r.get("fuentes", [])
                    evidencia = f"fuentes: {r.get('fuentes')}"
                except OSError as error:
                    ok, evidencia = False, f"la consulta fallo: {type(error).__name__}"
                paso(resultados, "FRIO-5", "consulta", ok, evidencia)
        finally:
            detener(servidor)


def main(argumentos):
    inicio = time.perf_counter()
    resultados = []
    recorrido(resultados, "--arbol" in argumentos)
    cumplidas = sum(ok for _, _, ok, _ in resultados)
    segundos = round(time.perf_counter() - inicio)
    print(f"\n{cumplidas} de {len(resultados)} pasos cumplidos en {segundos // 60} min {segundos % 60} s")
    return 0 if resultados and all(ok for _, _, ok, _ in resultados) and len(resultados) == 5 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
