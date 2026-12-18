# Ejecuto mi cadena un paso a la vez y muestro la forma de lo que un componente le entrega al siguiente.
# Si un paso falla, me detengo y digo cual. Sirve para encontrar donde no calzan dos componentes.
# Uso (desde la raiz, sin Docker ni clave):  python diagnostico.py "mi pregunta"
import sys

from servicio import cadena
from servicio.seguridad import filtrar_fragmentos, validar_pregunta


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


def main(pregunta):
    buscador, modelo = cadena.BuscadorSimulado(), cadena.ModeloSimulado()
    paso("validar_pregunta", validar_pregunta, pregunta)
    fragmentos = paso("buscar", buscador.buscar, pregunta)
    limpios, _ = paso("filtrar_fragmentos", filtrar_fragmentos, fragmentos)
    prompt = paso("construir_prompt", cadena.construir_prompt, pregunta, limpios)
    texto = paso("generar", modelo.generar, prompt)
    paso("empaquetar", cadena.empaquetar, texto, limpios)


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]) or "¿Dar paracetamol dos veces en el día es un cobro duplicado?")
