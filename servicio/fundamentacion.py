# Compruebo que una respuesta se apoya en los fragmentos que recibio el modelo.
#
# Son reglas mecanicas: ven cifras escritas en digitos, nombres de documento y respuestas sin ningun
# fragmento. No ven una afirmacion agregada sin cifras ni una cifra escrita con letras.
import re

CIFRAS = re.compile(r"\d+")
DOCUMENTOS = re.compile(r"[\w\-]+\.(?:pdf|docx?|txt|md)", re.I)
# las citas como [1] son numeros de fragmento, no cifras de la respuesta
CITAS = re.compile(r"\[\d+\]")


def problemas_de_respaldo(respuesta, fragmentos, sin_informacion, pregunta=""):
    """Devuelvo (codigo, detalle) por cada problema; lista vacia si la respuesta se sostiene.
    Una cifra que ya venia en la pregunta no es inventada: el modelo solo la repite."""
    problemas = []
    if not fragmentos and respuesta != sin_informacion:
        problemas.append(("sin_respaldo", "responde sin ningun fragmento"))
    apoyo = " ".join(f["texto"] for f in fragmentos) + " " + pregunta
    cifras_apoyo = set(CIFRAS.findall(apoyo))
    # busco las cifras sin las citas ni los nombres de documento: "[1]" y "reglas_2024.md" no son cifras dichas
    sin_ruido = DOCUMENTOS.sub("", CITAS.sub("", respuesta))
    for cifra in dict.fromkeys(CIFRAS.findall(sin_ruido)):
        if cifra not in cifras_apoyo:
            problemas.append(("cifra_inventada", f"{cifra} no esta en el apoyo"))
    fuentes = {f["fuente"] for f in fragmentos}
    for nombre in dict.fromkeys(DOCUMENTOS.findall(respuesta)):
        if nombre not in fuentes:
            problemas.append(("fuente_inventada", f"{nombre} no se recupero"))
    return problemas
