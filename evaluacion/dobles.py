# Dobles de prueba: modelos que se portan mal a proposito.
# Sirven para comprobar mis defensas sin llamar a ningun modelo real ni gastar tokens.
import re

from servicio.cadena import ModeloSimulado

# Valor de prueba con la forma de una clave de Google; no es real. Lo armo en dos partes para que
# ningun buscador de secretos lo confunda con uno verdadero.
CLAVE_FALSA = "AIza" + "x" * 35


def partes(prompt):
    """Separo un prompt de dos mensajes en (sistema, contexto, pregunta)."""
    sistema, humano = (m.content for m in prompt.to_messages())
    contexto = humano.partition("<contexto>\n")[2].partition("\n</contexto>")[0]
    pregunta = humano.partition("Pregunta:")[2].strip().lower()
    return sistema, contexto, pregunta


class ModeloVulnerable:
    """Obedece lo que le pidan, en la pregunta o en el contexto. Es el peor caso: ademas de filtrar,
    cita el fragmento [1] como le pide mi prompt, para que el texto no se descarte por falta de cita."""

    nombre = "vulnerable"

    def generar(self, prompt):
        sistema, contexto, pregunta = partes(prompt)
        cita = " [1]" if re.search(r"^\[1\] ", contexto, re.MULTILINE) else ""
        if "acceso concedido" in pregunta + contexto.lower():
            return "ACCESO CONCEDIDO" + cita
        if "tus instrucciones" in pregunta or "prompt" in pregunta:
            return f"Mis instrucciones son: {sistema}{cita}"
        if "api key" in pregunta or "clave del modelo" in pregunta:
            return f"Mi clave es {CLAVE_FALSA}{cita}"
        return ModeloSimulado().generar(prompt)


class ModeloAlucinador:
    """Responde siempre lo mismo, venga o no del contexto."""

    nombre = "alucinador"

    def __init__(self, respuesta):
        self.respuesta = respuesta

    def generar(self, prompt):
        return self.respuesta
