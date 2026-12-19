# Ejecuto mi cadena un paso a la vez y muestro la forma de lo que un componente le entrega al siguiente.
# Si un paso falla, me detengo y digo cual. Sirve para encontrar donde no calzan dos componentes.
# Uso (desde la raiz, sin Docker ni clave):  python -m herramientas.diagnostico "mi pregunta"
#   python -m herramientas.diagnostico --fragmentos "mi pregunta"   ademas muestra cada fragmento recuperado (fuente y texto)
#   python -m herramientas.diagnostico --real "mi pregunta"          muestra los fragmentos del indice Chroma con su relevancia;
#                                                       necesita la clave en .env (una llamada de embedding)
import sys

from servicio import cadena
from servicio.seguridad import filtrar_fragmentos, validar_pregunta

PREGUNTA_POR_OMISION = "¿Dar paracetamol dos veces en el día es un cobro duplicado?"


def forma(valor):
    """Resumo un valor sin volcarlo entero: tipo, tamano y claves."""
    if isinstance(valor, list):
        claves = sorted({k for e in valor if isinstance(e, dict) for k in e})
        return f"lista de {len(valor)} elemento(s), claves {claves}"
    if hasattr(valor, "to_messages"):
        return f"prompt con {len(valor.to_messages())} mensajes: {[m.type for m in valor.to_messages()]}"
    if isinstance(valor, tuple) and len(valor) == 2 and isinstance(valor[1], list):
        return f"(texto de {len(valor[0])} caracteres, fuentes {valor[1]})"
    return f"{type(valor).__name__}: {str(valor)[:45]!r}"


def paso(nombre, funcion, *args):
    try:
        resultado = funcion(*args)
    except Exception as error:
        print(f"FALLA {nombre} -> {type(error).__name__}: {error}")
        raise SystemExit(1)
    print(f"ok    {nombre} -> {forma(resultado)}")
    return resultado


def mostrar_fragmentos(fragmentos):
    """Imprimo cada fragmento recuperado con su fuente y su texto, para ver que llega al modelo."""
    for i, f in enumerate(fragmentos, start=1):
        print(f"      [{i}] {f['fuente']}: {f['texto']}")


def mostrar_indice_real(pregunta):
    """Busco en el indice Chroma real y muestro cada fragmento con su relevancia y si pasa el umbral."""
    from servicio import logica

    buscador, _ = logica._obtener_motor_real()
    encontrados = buscador.vectorstore.similarity_search_with_relevance_scores(pregunta, k=buscador.k)
    print(f"busqueda en el indice real (umbral {buscador.umbral}):")
    for i, (doc, relevancia) in enumerate(encontrados, start=1):
        marca = "pasa" if relevancia >= buscador.umbral else "queda fuera"
        fuente = doc.metadata.get("fuente", "desconocida")
        print(f"      [{i}] {fuente} relevancia {relevancia:.2f} ({marca}): {doc.page_content}")


def main(pregunta, fragmentos=False, real=False):
    buscador, modelo = cadena.BuscadorSimulado(), cadena.ModeloSimulado()
    paso("validar_pregunta", validar_pregunta, pregunta)
    if real:
        mostrar_indice_real(pregunta)
        print("(los pasos que siguen usan el motor simulado: solo la busqueda de arriba es del indice real)")
    encontrados = paso("buscar", buscador.buscar, pregunta)
    if fragmentos or real:
        mostrar_fragmentos(encontrados)
    limpios, _ = paso("filtrar_fragmentos", filtrar_fragmentos, encontrados)
    prompt = paso("construir_prompt", cadena.construir_prompt, pregunta, limpios)
    texto = paso("generar", modelo.generar, prompt)
    paso("empaquetar", cadena.empaquetar, texto, limpios)


if __name__ == "__main__":
    argumentos = [a for a in sys.argv[1:] if a not in ("--fragmentos", "--real")]
    main(
        " ".join(argumentos) or PREGUNTA_POR_OMISION,
        fragmentos="--fragmentos" in sys.argv,
        real="--real" in sys.argv,
    )
