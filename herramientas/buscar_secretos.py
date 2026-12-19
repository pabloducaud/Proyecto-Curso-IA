# Busco secretos en mis archivos, en git y (si le paso una imagen) dentro de la imagen de Docker.
# Imprime los hallazgos con el valor oculto, para no escribir la clave en la terminal.
# Es una red de seguridad, no un sustituto de revisar los cambios antes de cada commit.
# Uso (desde la raiz):  python -m herramientas.buscar_secretos [imagen]
import re
import shutil
import subprocess
import sys
from pathlib import Path

# clave con el formato de Google (AIza + 35 caracteres)
CLAVE_GOOGLE = re.compile(r"AIza[0-9A-Za-z_\-]{35}")
# variable en mayuscula cuyo nombre contiene KEY, TOKEN, SECRET o PASSWORD
NOMBRE = r"\b([A-Z][A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Z0-9_]*)"
NOMBRE_SECRETO = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.IGNORECASE)
# en archivos de texto y configuracion: NOMBRE=valor o NOMBRE: valor
ASIGNACION = re.compile(NOMBRE + r"\s*[=:]\s*([^\s#]+)")
# en codigo Python exijo comillas, para no confundir una variable del programa con un valor
ASIGNACION_PY = re.compile(NOMBRE + r"\s*=\s*[\"']([^\"']{8,})[\"']")
# variables publicas que la imagen oficial de Python trae en su capa base: GPG_KEY es el identificador
# publico de la clave con que Python verifica sus descargas, no un secreto mio
HEREDADAS_DE_LA_BASE = {"GPG_KEY"}
SUFIJOS_BINARIOS = {".png", ".jpg", ".jpeg", ".pdf", ".pptx", ".xlsx", ".docx", ".zip", ".sqlite3", ".bin"}
MAXIMO_BYTES = 1_000_000


def ocultar(valor):
    return valor[:3] + "***"


def es_referencia(valor):
    """Un valor que solo apunta a otra variable no es un secreto."""
    valor = valor.strip("\"'`,;")
    return (not valor) or valor.startswith("$") or valor.startswith("{{") or "os.environ" in valor or "getenv" in valor


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "").strip()


def archivos():
    """Reviso lo que git subiria con 'git add .': los versionados y los nuevos que no estan ignorados."""
    codigo, listado = git("ls-files", "--cached", "--others", "--exclude-standard")
    if codigo != 0:
        return [p for p in Path(".").rglob("*") if p.is_file() and ".git" not in p.parts and "venv" not in p.parts]
    rutas = [Path(r) for r in listado.splitlines() if r]
    return [p for p in rutas if p.is_file() and p.suffix.lower() not in SUFIJOS_BINARIOS]


def texto_con_secretos(texto):
    """Digo si un texto trae algo con forma de secreto. Lo usan el generador y el verificador del registro,
    con las mismas reglas que el buscador: ignoro referencias a otras variables y las heredadas de la base."""
    if CLAVE_GOOGLE.search(texto):
        return True
    for linea in texto.splitlines():
        for m in ASIGNACION.finditer(linea):
            if m.group(1) in HEREDADAS_DE_LA_BASE:
                continue
            if not es_referencia(m.group(2)):
                return True
    return False


def buscar_en_archivos():
    hallazgos = []
    for ruta in archivos():
        if ruta.stat().st_size > MAXIMO_BYTES or ruta.name == Path(__file__).name:
            continue
        texto = ruta.read_text(encoding="utf-8", errors="ignore")
        for n, linea in enumerate(texto.splitlines(), start=1):
            for m in CLAVE_GOOGLE.finditer(linea):
                hallazgos.append(f"{ruta}:{n} clave {ocultar(m.group())}")
            regla = ASIGNACION_PY if ruta.suffix == ".py" else ASIGNACION
            for m in regla.finditer(linea):
                if not es_referencia(m.group(2)):
                    hallazgos.append(f"{ruta}:{n} valor {ocultar(m.group(2))}")
    return hallazgos


def archivos_limpios():
    hallazgos = buscar_en_archivos()
    if hallazgos:
        return False, f"{len(hallazgos)} hallazgos: {hallazgos[:3]}"
    return True, "ningun valor con forma de secreto"


def env_ignorado():
    codigo, _ = git("check-ignore", "-q", ".env")
    return codigo == 0, ".env figura en .gitignore"


def env_no_versionado():
    _, listado = git("ls-files", ".env")
    return listado == "", "git no sigue el archivo .env"


def ejemplo_sin_valores():
    ruta = Path(".env.example")
    if not ruta.exists():
        return False, "no existe .env.example"
    con_valor = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if linea.strip().startswith("#"):
            continue
        nombre, _, valor = linea.partition("=")
        if NOMBRE_SECRETO.search(nombre) and valor.strip():
            con_valor.append(nombre)
    if con_valor:
        return False, f"secretos con valor: {con_valor}"
    return True, ".env.example existe y no trae secretos"


def docker_salida(*args):
    r = subprocess.run(["docker", *args], capture_output=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "").strip()


def imagen_limpia():
    if len(sys.argv) < 2:
        return True, "sin imagen indicada: no se reviso"
    if shutil.which("docker") is None:
        return False, "docker no esta instalado: no se pudo revisar la imagen"
    imagen = sys.argv[1]
    codigo, entorno = docker_salida("image", "inspect", "-f", "{{range .Config.Env}}{{println .}}{{end}}", imagen)
    if codigo != 0:
        return False, f"no existe la imagen {imagen}"
    _, historial = docker_salida("history", "--no-trunc", "--format", "{{.CreatedBy}}", imagen)
    sospechosos = []
    for linea in (entorno + "\n" + historial).splitlines():
        for m in ASIGNACION.finditer(linea):
            if m.group(1) in HEREDADAS_DE_LA_BASE:
                continue
            if not es_referencia(m.group(2)):
                sospechosos.append(ocultar(m.group(2)))
    if sospechosos:
        return False, f"{imagen} guarda {len(sospechosos)} valores"
    return True, f"{imagen} no guarda valores de secretos"


COMPROBACIONES = [
    ("SEC-1", "archivos sin secretos", archivos_limpios),
    ("SEC-2", ".env ignorado por git", env_ignorado),
    ("SEC-3", ".env fuera del repositorio", env_no_versionado),
    ("SEC-4", ".env.example sin secretos", ejemplo_sin_valores),
    ("SEC-5", "imagen sin secretos", imagen_limpia),
]


def ejecutar():
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        ok, evidencia = prueba()
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
