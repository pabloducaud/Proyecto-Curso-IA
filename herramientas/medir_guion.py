# Mido el guion de mi defensa tecnica contra el proyecto.
#
# Uso:
#     python -m herramientas.medir_guion
# Se ejecuta desde la raiz del repositorio. No juzga si el guion se entiende ni si suena natural: comprueba que
# lo que digo se puede verificar, que cabe en el tiempo y que la demo del guion es la que ensayo.
import re
import subprocess
import sys
import textwrap
from pathlib import Path

from evaluacion import ataques
from gobernanza import riesgos
from gobernanza import transferencia
from herramientas.contar_friccion import normal
from evaluacion.ejemplos_api import EJEMPLOS
from verificacion.verificar_readme import sin_secretos

GUION = Path("docs/defensa.md")
DECISIONES = Path("docs/decisiones.md")
LIMITACIONES = Path("docs/limitaciones.md")
PALABRAS_POR_MINUTO = 130
MINUTOS_TOTALES = 5
CLAVES = ("problema", "arquitectura", "riesgos", "demo", "cierre")
MAX_DIAPOSITIVAS = 8
TECNOLOGIAS = (
    "FastAPI", "Docker", "Gemini", "Chroma", "LangGraph", "Redis", "PostgreSQL", "Kubernetes", "uvicorn", "pydantic",
)
# carpetas que no son codigo mio (entornos, caches, pruebas) y archivos que pueden guardar secretos
IGNORAR = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "tests", "vectorstore", "node_modules"}
SUFIJOS = {".py", ".txt", ".yaml", ".yml", ""}
# el \b evita que un identificador como PED-1001 se lea como una decision
IDENTIFICADOR = re.compile(r"\b(R|D|LIM|T|A)-(\d{2})\b")
CIFRA = re.compile(r"\b(\d+)\s+(pruebas|riesgos|decisiones|limitaciones|ejemplos)\b")
PENDIENTE = re.compile(r"\[COMPLETAR\]|\bTODO\b", re.I)


def palabras(texto):
    return len(re.findall(r"\S+", texto))


def hablado(cuerpo):
    """Lo que digo en voz alta: sin tablas, listas, codigo ni notas (lineas que empiezan con >), porque lo que no
    se lee no ocupa tiempo."""
    lineas = [ln for ln in cuerpo.splitlines() if ln.strip() and not ln.startswith(("|", "- ", "```", "#", ">"))]
    return " ".join(lineas)


def secciones_del_guion(texto):
    """Lista de (clave, minutos, cuerpo) en el orden del archivo."""
    # los minutos pueden ser decimales: "1.5 min" o "1,5 min"
    patron = re.compile(r"^## \d+\. ([^\n(]+?) \((\d+(?:[.,]\d+)?) min\)\n(.*?)(?=^## |\Z)", re.M | re.S)
    return [
        (normal(titulo).split()[0], float(minutos.replace(",", ".")), cuerpo)
        for titulo, minutos, cuerpo in patron.findall(texto)
    ]


def cuerpo_de(texto, clave):
    for c, _, cuerpo in secciones_del_guion(texto):
        if c == clave:
            return cuerpo
    return ""


def ids_existentes():
    """Los identificadores que existen hoy, preguntados al proyecto y no a una lista que lleve yo dentro."""
    decisiones = re.findall(r"^## (D-\d{2})", DECISIONES.read_text(encoding="utf-8"), re.M)
    limitaciones = re.findall(r"^\| (LIM-\d{2}) ", LIMITACIONES.read_text(encoding="utf-8"), re.M)
    return {
        "R": {r["id"] for r in riesgos.RIESGOS},
        "D": set(decisiones),
        "LIM": set(limitaciones),
        "T": {o["id"] for o in transferencia.OBSERVACIONES},
        "A": {a["id"] for a in ataques.ATAQUES},
    }


def citados(cuerpo):
    return {f"{p}-{n}" for p, n in IDENTIFICADOR.findall(cuerpo)}


def secciones_y_tiempo(texto):
    hechas = secciones_del_guion(texto)
    claves = [c for c, _, _ in hechas]
    faltan = [c for c in CLAVES if c not in claves]
    if faltan:
        return False, "faltan las secciones: " + ", ".join(faltan)
    if claves != list(CLAVES):
        return False, "el orden debe ser: " + ", ".join(CLAVES)
    total = sum(m for _, m, _ in hechas)
    if abs(total - MINUTOS_TOTALES) > 1e-9:
        return False, f"las secciones suman {total:g} min y la defensa dura {MINUTOS_TOTALES}"
    return True, f"5 secciones, {total:g} minutos en total"


def palabras_por_seccion(texto):
    problemas, partes = [], []
    for clave, minutos, cuerpo in secciones_del_guion(texto):
        if clave == "demo":
            continue
        n = palabras(hablado(cuerpo))
        tope = int(minutos * PALABRAS_POR_MINUTO)
        partes.append(f"{clave} {n}/{tope}")
        if n > tope:
            problemas.append(f"{clave}: {n} palabras y caben {tope} en {minutos:g} min")
    if not partes:
        return False, "no hay secciones habladas que medir"
    if problemas:
        return False, "; ".join(problemas)
    return True, "; ".join(partes)


def identificadores(texto):
    existen = ids_existentes()
    problemas = []
    todos = citados(texto)
    for id_ in sorted(todos):
        if id_ not in existen[id_.split("-")[0]]:
            problemas.append(f"{id_} no existe")
    for clave, prefijo in (("arquitectura", "D"), ("riesgos", "R"), ("riesgos", "LIM")):
        propios = citados(cuerpo_de(texto, clave))
        if not any(i.startswith(prefijo + "-") for i in propios):
            problemas.append(f"{clave} no cita ningun {prefijo}-")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(todos)} identificadores citados, todos existen"


def riesgos_mayores(texto):
    mayor = max(riesgos.residual(r) for r in riesgos.RIESGOS)
    debidos = sorted(r["id"] for r in riesgos.RIESGOS if riesgos.residual(r) == mayor)
    propios = citados(cuerpo_de(texto, "riesgos"))
    faltan = [i for i in debidos if i not in propios]
    if faltan:
        return False, f"con residual {mayor}, el mas alto, no se nombra: " + ", ".join(faltan)
    return True, f"se nombran los de residual {mayor}: " + ", ".join(debidos)


def pruebas_que_pasan():
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"], capture_output=True, text=True)
    m = re.search(r"(\d+) passed", r.stdout)
    return int(m.group(1)) if m else 0


def cifras(texto):
    citadas = CIFRA.findall(texto)
    if not citadas:
        return False, "el guion no cita ninguna cifra que comprobar"
    existen = ids_existentes()
    reales = {
        "riesgos": len(existen["R"]),
        "decisiones": len(existen["D"]),
        "limitaciones": len(existen["LIM"]),
        "ejemplos": len(EJEMPLOS),
    }
    if any(sustantivo == "pruebas" for _, sustantivo in citadas):
        reales["pruebas"] = pruebas_que_pasan()
    problemas = [f"dice {n} {s} y hay {reales[s]}" for n, s in citadas if int(n) != reales[s]]
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(citadas)} cifras citadas, todas coinciden"


def archivos_de_codigo():
    for ruta in Path(".").rglob("*"):
        if not ruta.is_file() or IGNORAR & set(ruta.parts):
            continue
        if ruta.name == Path(__file__).name or ruta.name.startswith(".env"):
            continue
        if ruta.suffix in SUFIJOS:
            yield ruta


def tecnologias(texto):
    mencionadas = [t for t in TECNOLOGIAS if re.search(rf"\b{t}\b", texto, re.I)]
    if not mencionadas:
        return False, "el guion no nombra ninguna tecnologia"
    codigo = "\n".join(r.read_text(encoding="utf-8", errors="ignore").lower() for r in archivos_de_codigo())
    ausentes = [t for t in mencionadas if t.lower() not in codigo]
    if ausentes:
        return False, ", ".join(ausentes) + " no aparece en el codigo ni en la configuracion"
    return True, "todas existen en el proyecto: " + ", ".join(mencionadas)


def diapositivas(texto):
    m = re.search(r"^## Diapositivas\n(.*)", texto, re.M | re.S)
    if not m:
        return False, "falta la seccion Diapositivas"
    filas = re.findall(r"^\| (\d+) \| ([^|]+?) \| ([^|]+?) \|$", m.group(1), re.M)
    if not filas:
        return False, "la tabla de diapositivas esta vacia"
    if len(filas) > MAX_DIAPOSITIVAS:
        return False, f"{len(filas)} diapositivas y el maximo es {MAX_DIAPOSITIVAS}"
    usadas = {normal(s).split()[0] for _, s, _ in filas}
    sin = [c for c in CLAVES if c not in usadas]
    if sin:
        return False, "ninguna diapositiva para: " + ", ".join(sin)
    return True, f"{len(filas)} diapositivas cubren las 5 secciones"


def demo_coincide(texto):
    from herramientas import ensayo_demo  # aqui y no arriba, porque ensayo_demo importa este modulo y se crearia un ciclo

    listados = re.findall(r"^- (PASO-\d+) (.+)$", cuerpo_de(texto, "demo"), re.M)
    if not listados:
        return False, "la seccion Demo no lista pasos PASO-n"
    reales = [(p["id"], p["titulo"]) for p in ensayo_demo.PASOS]
    if len(listados) != len(reales):
        return False, f"el guion lista {len(listados)} pasos y la demo tiene {len(reales)}"
    for (id_g, t_g), (id_d, t_d) in zip(listados, reales):
        if id_g != id_d or normal(t_g) != normal(t_d):
            return False, f"{id_g} dice '{t_g}' y la demo '{t_d}'"
    return True, f"los {len(reales)} pasos coinciden con herramientas/ensayo_demo.py"


def pendientes_y_secretos(texto):
    if PENDIENTE.search(texto):
        return False, "quedan marcas de pendiente en el guion"
    ok, evidencia = sin_secretos(texto)
    return ok, "sin pendientes; " + evidencia if ok else evidencia


def main():
    if not GUION.exists():
        print(f"no existe {GUION}")
        return 1
    texto = GUION.read_text(encoding="utf-8")
    comprobaciones = [
        ("GUION-1", "secciones y tiempo", secciones_y_tiempo(texto)),
        ("GUION-2", "palabras", palabras_por_seccion(texto)),
        ("GUION-3", "identificadores", identificadores(texto)),
        ("GUION-4", "riesgos mayores", riesgos_mayores(texto)),
        ("GUION-5", "cifras", cifras(texto)),
        ("GUION-6", "tecnologias", tecnologias(texto)),
        ("GUION-7", "diapositivas", diapositivas(texto)),
        ("GUION-8", "demo", demo_coincide(texto)),
        ("GUION-9", "pendientes y secretos", pendientes_y_secretos(texto)),
    ]
    cumplidas = 0
    for id_, nombre, (ok, evidencia) in comprobaciones:
        cumplidas += ok
        marca = "PASA " if ok else "FALLA"
        print(textwrap.fill(f"{marca} {id_} {nombre} -> {evidencia}", 70, subsequent_indent="      "), flush=True)
    total = len(comprobaciones)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return 0 if cumplidas == total else 1


if __name__ == "__main__":
    sys.exit(main())
