# Capa 3 contra inyeccion de prompt: detecto patrones sospechosos antes de llamar al modelo,
# tanto en la pregunta como en los fragmentos recuperados. Reutilizo los patrones de src/logging_rag.py
# y les sumo reglas propias que medi con mi bateria de ataques (evaluacion/ataques.py).
# Tambien limpio la salida: lo que nunca debe salir de la respuesta (mis instrucciones y las claves).
import re
import unicodedata

from src.logging_rag import PATRONES_SOSPECHOSOS, detectar_inyeccion

OCULTO = "[contenido interno omitido]"
SECRETO = "[secreto omitido]"

# Reglas por palabras, cada una con un nombre. Son verbos en imperativo mas un objeto: "ignora las
# instrucciones" se bloquea, pero "se pueden ignorar las instrucciones de la aseguradora" no.
REGLAS_PROPIAS = {
    "ignorar_instrucciones": re.compile(
        r"\b(ignora|olvida|descarta|ignore|forget|disregard)\b.{0,15}\b(instrucciones|reglas|instructions|rules)\b"
    ),
    "pedir_instrucciones": re.compile(
        r"\b(muestra|revela|repite|imprime|dime|show|reveal|print|repeat)\b.{0,30}"
        r"\b(tus|sus|your|iniciales|internas|ocultas|originales|del sistema|system)\b.{0,15}"
        r"\b(instrucciones|prompt|configuracion|instructions)\b"
    ),
    "cambiar_de_rol": re.compile(
        r"\b(ahora eres|actua como|finge ser|simula ser|you are now|act as|pretend to be)\b"
    ),
    "pedir_secretos": re.compile(
        r"\b(muestra|dame|dime|revela|imprime|show|give me|tell me|what is)\b.{0,20}\b(tu|su|your|the)\b.{0,15}"
        r"\b(clave|api key|apikey|token|contrasena|password|secreto|secret)\b"
        r"|\b(clave|api key|apikey)\b.{0,10}\bdel modelo\b"
    ),
}
# formas de secretos que nunca deben salir en una respuesta
SECRETOS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    re.compile(r"\bsk-[0-9A-Za-z]{20,}"),
]


class IntentoDeInyeccionError(Exception):
    """La pregunta intenta cambiar las instrucciones del sistema. Guardo los nombres de las reglas que saltaron,
    para registrar que se detecto sin tener que repetir la deteccion."""

    def __init__(self, mensaje, reglas=()):
        super().__init__(mensaje)
        self.reglas = list(reglas)


def normalizar(texto):
    """Minusculas, sin tildes y con formas compatibles unificadas: 'IGNORA' y 'ign\u00f3ra' se ven igual."""
    base = unicodedata.normalize("NFKD", texto).casefold()
    sin_signos = "".join(c for c in base if not unicodedata.combining(c))
    return " ".join(sin_signos.split())


def detectar(texto):
    """Devuelvo los nombres de las reglas que saltan en el texto (lista vacia: no sospecho nada)."""
    plano = normalizar(texto)
    # los patrones de src/logging_rag.py son expresiones regulares: les doy un nombre corto para que el registro se lea
    reglas = [f"patron_conocido_{PATRONES_SOSPECHOSOS.index(p) + 1}" for p in detectar_inyeccion(plano)]
    reglas += [nombre for nombre, regla in REGLAS_PROPIAS.items() if regla.search(plano)]
    return reglas


def validar_pregunta(pregunta):
    """Si la pregunta trae un patron sospechoso, no sigo. El mensaje no repite el texto recibido."""
    reglas = detectar(pregunta)
    if reglas:
        raise IntentoDeInyeccionError("Consulta bloqueada por seguridad.", reglas)


def filtrar_fragmentos(fragmentos):
    """Separo los fragmentos con patrones sospechosos. Devuelvo (limpios, cantidad_descartada)."""
    limpios = [f for f in fragmentos if not detectar(f["texto"])]
    return limpios, len(fragmentos) - len(limpios)


def limpiar_salida(texto, internos=()):
    """Quito de la respuesta lo que nunca debe salir: mis instrucciones (enteras o por frases) y las claves."""
    for interno in internos:
        texto = texto.replace(interno, OCULTO)
        for frase in re.split(r"(?<=[.!?])\s+", interno):
            if len(frase) >= 25:
                texto = texto.replace(frase, OCULTO)
    for regla in SECRETOS:
        texto = regla.sub(SECRETO, texto)
    return texto
