# Analisis de una cuenta medica (RF-04): busco posibles duplicidades con las reglas de mi corpus.
#
# Es un motor de reglas, sin modelo: el mismo resultado cada vez, sin red, sin clave y sin costo.
# Cada hallazgo cita el documento de reglas en que se apoya (corpus/). Primero comparo la fecha y despues
# el nombre (fechas_distintas.md). El analisis solo prioriza: la decision de anular la toma una persona.
# Los nombres de las prestaciones nunca van a los registros: pueden identificar a una persona.
import logging

from servicio.seguridad import normalizar

logger = logging.getLogger("servicio")

# catalogo de nombres equivalentes (nombres_equivalentes.md). El par Hemograma / Recuento sanguineo completo
# viene del criterio CA-05 de mi ficha. Es un catalogo corto: lo que no este aqui no se reconoce.
EQUIVALENCIAS = [
    {"radiografia de torax", "rx torax"},
    {"tomografia computada de encefalo", "tac de cerebro"},
    {"electrocardiograma", "ecg"},
    {"consulta medica", "atencion medica ambulatoria"},
    {"hemograma", "recuento sanguineo completo"},
]
SESIONES = ("kinesiologia", "fonoaudiologia")
INSUMOS = ("guante", "jeringa", "gasa", "aguja", "suero")
# ventana estricta de ventana_kinesiologia.md: menos de 4 horas es duplicado, exactamente 4 horas no
VENTANA_SESIONES_MIN = 240
# nombres_equivalentes.md dice "pocos minutos"; lo interpreto como 30 minutos o menos
VENTANA_EQUIVALENTES_MIN = 30
ORDEN_NIVEL = {"alto": 0, "medio": 1, "bajo": 2}


def minutos(hora):
    return None if hora is None else hora.hour * 60 + hora.minute


def clave(nombre):
    """Nombre normalizado y llevado al representante de su grupo de equivalencias, si tiene uno."""
    plano = normalizar(nombre)
    for grupo in EQUIVALENCIAS:
        if plano in grupo:
            return sorted(grupo)[0]
    return plano


def hallazgo(nivel, motivo, regla):
    return {"nivel_riesgo": nivel, "motivo": motivo, "regla": regla}


def evaluar_par(a, b):
    """Comparo dos lineas y devuelvo el hallazgo (sin items) o None si no hay sospecha."""
    if a["fecha"] != b["fecha"]:
        return None
    if "dia cama" in a["plano"] and "dia cama" in b["plano"]:
        return hallazgo("alto", "Dos lineas de dia cama en la misma fecha.", "dia_cama.md")
    if a["clave"] != b["clave"]:
        return None
    ha, hb = minutos(a["hora"]), minutos(b["hora"])
    diferencia = None if ha is None or hb is None else abs(ha - hb)
    mismo_nombre = a["plano"] == b["plano"]
    if any(s in a["plano"] for s in SESIONES):
        if diferencia is None or diferencia < VENTANA_SESIONES_MIN:
            return hallazgo("medio", "Dos sesiones del mismo tipo el mismo dia separadas por menos de 4 horas.",
                            "ventana_kinesiologia.md")
        return None
    if any(i in a["plano"] for i in INSUMOS):
        if a["cantidad"] == b["cantidad"] and ha == hb:
            return hallazgo("bajo", "Mismo insumo, misma cantidad y misma hora.", "insumos_repetidos.md")
        return None
    if not mismo_nombre:
        if diferencia is None or diferencia <= VENTANA_EQUIVALENTES_MIN:
            return hallazgo("medio", "Dos nombres equivalentes para la misma prestacion el mismo dia.",
                            "nombres_equivalentes.md")
        return None
    if diferencia is None:
        return hallazgo("medio", "Misma prestacion y misma fecha, sin hora para descartar una dosis o un control distinto.",
                        "regla_misma_hora.md")
    if diferencia == 0:
        return hallazgo("alto", "Misma prestacion, misma fecha y misma hora.", "regla_misma_hora.md")
    return None


def agrupar(pares, total):
    """Uno en un solo hallazgo las lineas que quedaron conectadas por pares con la misma regla."""
    padre = list(range(total))

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i

    for i, j, h in pares:
        padre[raiz(i)] = raiz(j)
    grupos = {}
    for i, j, h in pares:
        grupos.setdefault((raiz(i), h["regla"]), {"items": set(), "h": h})
        grupos[(raiz(i), h["regla"])]["items"] |= {i + 1, j + 1}
        # si un grupo mezcla niveles, queda el mas alto
        actual = grupos[(raiz(i), h["regla"])]["h"]
        if ORDEN_NIVEL[h["nivel_riesgo"]] < ORDEN_NIVEL[actual["nivel_riesgo"]]:
            grupos[(raiz(i), h["regla"])]["h"] = h
    return [{"items": sorted(g["items"]), **g["h"]} for g in grupos.values()]


def analizar(prestaciones):
    """Recibo la lista de prestaciones ya validada y devuelvo (cantidad, hallazgos), los de riesgo alto primero."""
    lineas = [
        {
            "plano": normalizar(p.nombre),
            "clave": clave(p.nombre),
            "fecha": p.fecha,
            "hora": p.hora,
            "cantidad": p.cantidad,
        }
        for p in prestaciones
    ]
    pares = []
    for i in range(len(lineas)):
        for j in range(i + 1, len(lineas)):
            h = evaluar_par(lineas[i], lineas[j])
            if h:
                pares.append((i, j, h))
    hallazgos = sorted(agrupar(pares, len(lineas)), key=lambda x: (ORDEN_NIVEL[x["nivel_riesgo"]], x["items"]))
    # solo cantidades: ni nombres ni fechas van al registro
    logger.info("analisis atendido prestaciones=%d hallazgos=%d", len(lineas), len(hallazgos))
    return len(lineas), hallazgos
