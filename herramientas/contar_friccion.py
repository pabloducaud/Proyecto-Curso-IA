# Cuento las fricciones de mi diario por seccion del README.
#
# Uso:
#     python -m herramientas.contar_friccion
#     python -m herramientas.contar_friccion --readme README.md
# Con --readme compruebo que el README tenga cada seccion que el diario pide.
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

DIARIO = Path("docs/diario_de_friccion.md")


def normal(texto):
    """Minusculas y sin tildes, para comparar titulos sin que importe como se escriban."""
    base = unicodedata.normalize("NFKD", texto).casefold()
    return "".join(c for c in base if not unicodedata.combining(c))


def secciones(texto):
    """Devuelvo {titulo normalizado: cuerpo} de los encabezados de nivel 1 a 3."""
    partes = re.split(r"^(#{1,3}) +(.+)$", texto, flags=re.M)
    resultado = {}
    for i in range(1, len(partes), 3):
        resultado[normal(partes[i + 1])] = partes[i + 2]
    return resultado


def leer_diario(ruta=DIARIO):
    """Devuelvo la seccion de cada fila numerada de la tabla (filas de exactamente 4 celdas)."""
    filas = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if len(celdas) == 4 and celdas[0].isdigit():
            filas.append(celdas[3])
    return filas


def falta_en(readme, seccion):
    partes = secciones(readme.read_text(encoding="utf-8"))
    if normal(seccion) == "descripcion":
        # la descripcion no lleva titulo propio: son las lineas que siguen al titulo principal
        primero = next(iter(partes.values()), "")
        return len([ln for ln in primero.splitlines() if ln.strip()]) < 3
    return not any(normal(seccion) in titulo for titulo in partes)


def main(argumentos):
    filas = leer_diario()
    cuentas = Counter(filas)
    orden = sorted(cuentas.items(), key=lambda x: (-x[1], x[0]))
    for seccion, n in orden:
        print(f"{seccion:<22}{n}")
    print(f"\n{len(filas)} fricciones en {len(cuentas)} secciones")
    if "--readme" not in argumentos:
        return 0
    readme = Path(argumentos[argumentos.index("--readme") + 1])
    faltan = [s for s in cuentas if falta_en(readme, s)]
    for s in faltan:
        print(f"FALTA la seccion {s}")
    if faltan:
        return 1
    print(f"{readme} tiene las {len(cuentas)} secciones del diario")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
