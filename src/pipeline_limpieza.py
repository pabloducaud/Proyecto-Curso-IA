# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Limpieza de texto para evaluar las respuestas de mi detector de duplicidad en cuentas medicas.
import re
from collections import Counter

def limpiar_texto(texto: str) -> str:
    """Normaliza el texto: minusculas y sin puntuacion."""
    if not isinstance(texto, str):
        tipo = type(texto).__name__
        raise TypeError(f"limpiar_texto espera str, no {tipo}")
    texto = texto.lower()
    texto = re.sub(r"[^\w\s]", "", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto

def tokenizar(texto_limpio: str) -> list[str]:
    """Convierte texto limpio en una lista de tokens."""
    return texto_limpio.split()

def vectorizar(tokens: list[str]) -> Counter:
    """Cuenta cuantas veces aparece cada token."""
    return Counter(tokens)

def procesar_texto(texto: str) -> list[str]:
    """Limpia y tokeniza en un solo paso."""
    return tokenizar(limpiar_texto(texto))