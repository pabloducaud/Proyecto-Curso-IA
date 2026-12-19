"""Ejecuta los escenarios de extremo a extremo contra mi solucion levantada con Docker.

Uso (desde la raiz, con la composicion en marcha y MODO_SIMULADO=1):
    python -m herramientas.ejecutar_escenarios [--destino interfaz|api] [--dos-veces]

Por omision usa la interfaz, como lo haria una persona. --destino api llama directo a la API (para diagnosticar).
--dos-veces repite la ejecucion y compara que el resultado sea el mismo. Termina con codigo 0 solo si todo se cumple.
"""

import sys
import time

import httpx2

from evaluacion.escenarios import ESCENARIOS

DESTINOS = {
    "interfaz": "http://127.0.0.1:8080",
    "api": "http://127.0.0.1:8000",
}


def enviar(base, pregunta, destino):
    """Hago la peticion por el camino de cada destino y respeto el contrato de cada uno."""
    if destino == "interfaz":
        # la interfaz recibe la pregunta en la direccion
        return httpx2.get(base + "/preguntar", params={"texto": pregunta}, timeout=60)
    # la API recibe un cuerpo JSON
    return httpx2.post(base + "/consulta", json={"pregunta": pregunta}, timeout=60)


def evaluar(escenario, respuesta):
    """Devuelvo los motivos por los que el escenario no se cumple (lista vacia: pasa)."""
    motivos = []
    if respuesta.status_code != escenario["estado"]:
        motivos.append(f"estado {respuesta.status_code}, se esperaba {escenario['estado']}")
    texto = respuesta.text
    for esperado in escenario["contiene"]:
        if esperado not in texto:
            motivos.append(f"falta {esperado!r}")
    for prohibido in escenario.get("no_contiene", []):
        if prohibido in texto:
            motivos.append(f"no debia aparecer {prohibido!r}")
    if "fuentes" in escenario:
        try:
            fuentes = respuesta.json().get("fuentes")
        except ValueError:
            fuentes = None
        if fuentes != escenario["fuentes"]:
            motivos.append(f"fuentes {fuentes}, se esperaba {escenario['fuentes']}")
    return motivos


def correr(destino="interfaz"):
    """Ejecuto todos los escenarios sin detenerme en el primer fallo; devuelvo un resultado por cada uno."""
    base = DESTINOS[destino]
    resultados = []
    for e in ESCENARIOS:
        inicio = time.perf_counter()
        try:
            respuesta = enviar(base, e["pregunta"], destino)
            motivos = evaluar(e, respuesta)
            estado, cuerpo = respuesta.status_code, respuesta.text
        except httpx2.HTTPError as error:
            motivos = [f"sin respuesta: {type(error).__name__}"]
            estado, cuerpo = 0, ""
        ms = round((time.perf_counter() - inicio) * 1000)
        resultados.append(
            {
                "id": e["id"],
                "categoria": e["categoria"],
                "estado": estado,
                "ms": ms,
                "motivos": motivos,
                "cuerpo": cuerpo,
                "descripcion": e["descripcion"],
            }
        )
    return resultados


def imprimir(resultados):
    for r in resultados:
        marca = "PASA " if not r["motivos"] else "FALLA"
        print(f"{marca} {r['id']} {r['categoria']:<16} {r['estado']:>3} {r['ms']:>4} ms  {r['descripcion']}")
        for motivo in r["motivos"]:
            print(f"      -> {motivo}")
    cumplidos = sum(1 for r in resultados if not r["motivos"])
    print(f"\n{cumplidos} de {len(resultados)} escenarios cumplidos")
    return cumplidos == len(resultados)


def firma(resultados):
    """Lo que debe repetirse igual entre dos corridas: estado y motivos. Los milisegundos no."""
    return [(r["id"], r["estado"], tuple(r["motivos"])) for r in resultados]


if __name__ == "__main__":
    destino = "interfaz"
    if "--destino" in sys.argv:
        destino = sys.argv[sys.argv.index("--destino") + 1]
    primera = correr(destino)
    todo_bien = imprimir(primera)
    if "--dos-veces" in sys.argv:
        igual = firma(primera) == firma(correr(destino))
        print("Segunda corrida: " + ("mismos resultados" if igual else "RESULTADOS DISTINTOS"))
        todo_bien = todo_bien and igual
    sys.exit(0 if todo_bien else 1)
