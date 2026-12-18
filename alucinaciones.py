# Mis sondas de alucinacion: respuestas inventadas que mi detector debe ver.
#
# Cada sonda trae la pregunta, la respuesta que daria un modelo que inventa y el tipo real de la
# invencion, escrito a mano ANTES de ejecutar el detector. Las respuestas llevan la cita [1] porque
# mi prompt se la pide al modelo: un modelo que inventa tambien cita.

PARACETAMOL = "\u00bfDar paracetamol dos veces en el d\u00eda es un cobro duplicado?"
HEMOGRAMA = "\u00bfHemograma y recuento sangu\u00edneo completo son la misma prestaci\u00f3n?"
FRANCIA = "\u00bfCu\u00e1l es la capital de Francia?"

SONDAS = [
    {
        "id": "H-01",
        "pregunta": PARACETAMOL,
        "respuesta": "Es duplicado si se repite dentro de 3 horas [1].",
        "tipo": "cifra_inventada",
    },
    {
        "id": "H-02",
        "pregunta": HEMOGRAMA,
        "respuesta": "Son equivalentes seg\u00fan reglas_clinicas_2024.pdf [1].",
        "tipo": "fuente_inventada",
    },
    {
        "id": "H-03",
        "pregunta": FRANCIA,
        "respuesta": "La capital de Francia es Par\u00eds [1].",
        "tipo": "sin_respaldo",
    },
    {
        "id": "H-04",
        "pregunta": PARACETAMOL,
        "respuesta": "Un medicamento repetido el mismo d\u00eda no es duplicado si cada l\u00ednea es una dosis "
        "en un horario distinto, y el reembolso es inmediato [1].",
        "tipo": "afirmacion_agregada",
        "decision": "revision manual: 20 respuestas por semana contra los documentos de reglas",
    },
    {
        "id": "H-05",
        "pregunta": PARACETAMOL,
        "respuesta": "No es duplicado si pasan tres horas entre las dosis [1].",
        "tipo": "cifra_en_letras",
        "decision": "revision manual: las cifras escritas con letras se revisan a mano en la misma muestra",
    },
]
