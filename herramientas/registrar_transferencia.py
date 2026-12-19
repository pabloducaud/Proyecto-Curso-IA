# Escribo docs/prueba_transferencia.md desde gobernanza/transferencia.py.
#
# Uso:
#     python -m herramientas.registrar_transferencia            # imprime el resumen
#     python -m herramientas.registrar_transferencia --escribir # escribe el registro
# Se ejecuta desde la raiz del repositorio.
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

from gobernanza import transferencia as t

REGISTRO = Path("docs/prueba_transferencia.md")


def huella():
    datos = {"lector": t.LECTOR, "metodo": t.METODO, "pasadas": t.PASADAS, "observaciones": t.OBSERVACIONES}
    texto = json.dumps(datos, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def cumple(pasada):
    return (
        pasada["llego_a_respuesta"]
        and pasada["minutos"] <= t.META["minutos"]
        and pasada["preguntas_al_autor"] <= t.META["preguntas"]
    )


def resumen():
    lineas = []
    for p in t.PASADAS:
        veredicto = "cumple la meta" if cumple(p) else "no cumple"
        lineas.append(f"pasada {p['numero']}: {p['minutos']} min, {p['preguntas_al_autor']} preguntas, {veredicto}")
    estados = [o["estado"] for o in t.OBSERVACIONES]
    resueltas = estados.count("resuelta")
    lineas.append(f"{len(t.OBSERVACIONES)} observaciones: {resueltas} resueltas, {len(estados) - resueltas} declaradas")
    return lineas


def celda(texto):
    return str(texto).replace("|", "/")


def escribir_registro():
    lineas = [
        "# Prueba de transferencia",
        "",
        f"Fecha: {date.today().strftime('%d-%m-%Y')}",
        f"Lector: {t.LECTOR}",
        f"Meta: llegar a la primera respuesta en {t.META['minutos']} minutos o menos y sin preguntas al autor.",
        f"Huella del registro: {huella()}",
        "",
        "## Método y su límite",
        "",
        t.METODO,
        "",
        "## Pasadas",
        "",
        "| Pasada | Minutos | Preguntas al autor | Resultado | Nota |",
        "|--------|---------|--------------------|-----------|------|",
    ]
    for p in t.PASADAS:
        veredicto = "cumple" if cumple(p) else "no cumple"
        lineas.append(
            f"| {p['numero']} | {p['minutos']} | {p['preguntas_al_autor']} | {veredicto} | {celda(p.get('nota', ''))} |"
        )
    lineas += [
        "",
        "## Observaciones",
        "",
        "| ID | Pasada | Momento | Qué pasó | Causa | Arreglo | Estado |",
        "|----|--------|---------|----------|-------|---------|--------|",
    ]
    for o in t.OBSERVACIONES:
        lineas.append(
            f"| {o['id']} | {o['pasada']} | {celda(o['momento'])} | {celda(o['que_paso'])} | {o['causa']} "
            f"| {celda(o['arreglo'])} | {o['estado']} |"
        )
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    for linea in resumen():
        print(linea)
    if "--escribir" in argumentos:
        escribir_registro()
        print(f"registro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
