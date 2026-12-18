# Capa 3 contra inyeccion de prompt: detecto patrones sospechosos antes de llamar al modelo,
# tanto en la pregunta como en los fragmentos recuperados. Reutilizo los patrones de src/logging_rag.py.
from src.logging_rag import detectar_inyeccion


class IntentoDeInyeccionError(Exception):
    """La pregunta intenta cambiar las instrucciones del sistema."""


def validar_pregunta(pregunta):
    """Si la pregunta trae un patron sospechoso, no sigo. El mensaje no repite el texto recibido."""
    if detectar_inyeccion(pregunta):
        raise IntentoDeInyeccionError("Consulta bloqueada por seguridad.")


def filtrar_fragmentos(fragmentos):
    """Separo los fragmentos con patrones sospechosos. Devuelvo (limpios, cantidad_descartada)."""
    limpios = [f for f in fragmentos if not detectar_inyeccion(f["texto"])]
    return limpios, len(fragmentos) - len(limpios)
