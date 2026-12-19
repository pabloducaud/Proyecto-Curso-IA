# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Evaluo la recuperacion de reglas de mi detector de duplicidad en cuentas medicas.
from datetime import date
from pathlib import Path

from .rag_indexer import CHUNK_OVERLAP, CHUNK_SIZE, cargar_vectorstore, crear_embeddings

# Evaluacion de la recuperacion de mi RAG: precision y exhaustividad (recall) @k.
# Los ids relevantes los etiquete leyendo el corpus (corpus/*.md), antes de correr el retriever.
# Uso (desde la raiz):  python -m src.evaluador_rag

RAIZ = Path(__file__).resolve().parents[1]
RUTA_RESULTADOS = RAIZ / "resultados/resultados_evaluacion_rag.txt"

casos_evaluacion = [
    {"pregunta": "¿Qué pasa si el mismo examen aparece dos veces a la misma hora en una cuenta?",
     "ids_relevantes": {"regla_misma_hora_0"}},
    {"pregunta": "¿Rx tórax y Radiografía de tórax se consideran la misma prestación?",
     "ids_relevantes": {"nombres_equivalentes_0", "nombres_equivalentes_1"}},
    {"pregunta": "¿Cuánto tiempo debe pasar entre dos sesiones de fonoaudiología para que no sean duplicado?",
     "ids_relevantes": {"ventana_kinesiologia_0"}},
    {"pregunta": "¿Se pueden cobrar dos días cama la misma fecha si el paciente cambió de servicio?",
     "ids_relevantes": {"dia_cama_0"}},
    {"pregunta": "¿Cuándo un guante o una jeringa repetida se revisa como posible duplicado?",
     "ids_relevantes": {"insumos_repetidos_0"}},
    {"pregunta": "¿Cuántas anestesias generales se cobran en una misma cirugía?",
     "ids_relevantes": {"pabellon_anestesia_0"}},
    {"pregunta": "Si un paciente tuvo dos operaciones distintas el mismo día, ¿puede tener dos pabellones?",
     "ids_relevantes": {"pabellon_anestesia_1"}},
    {"pregunta": "¿Dar paracetamol dos veces en el día es un cobro duplicado?",
     "ids_relevantes": {"medicamentos_dosis_0"}},
    {"pregunta": "¿Una radiografía repetida al día siguiente es un duplicado?",
     "ids_relevantes": {"fechas_distintas_0"}},
    {"pregunta": "¿Qué significa que un hallazgo tenga riesgo medio de devolución?",
     "ids_relevantes": {"niveles_riesgo_0"}},
    {"pregunta": "¿Qué conviene hacer antes de reenviar una cuenta que fue devuelta?",
     "ids_relevantes": {"causas_devolucion_1"}},
    {"pregunta": "¿Por qué las aseguradoras rechazan las cuentas médicas?",
     "ids_relevantes": {"causas_devolucion_0"}},
    {"pregunta": "¿Quién aprueba la anulación de una prestación duplicada?",
     "ids_relevantes": {"anulacion_supervision_0"}},
    # El corpus no responde esta pregunta: no tiene ids relevantes (su recall queda fuera del promedio).
    {"pregunta": "¿Cuál es el horario de atención de la clínica?",
     "ids_relevantes": set()},
]


def precision_at_k(ids_recuperados, ids_relevantes):
    """Fraccion de los ids recuperados que son relevantes (0.0 si no hay ninguno)."""
    if not ids_recuperados:
        return 0.0
    acertados = [i for i in ids_recuperados if i in ids_relevantes]
    return len(acertados) / len(ids_recuperados)


def recall_at_k(ids_recuperados, ids_relevantes):
    """Fraccion de los ids relevantes que se recuperaron (None si el caso no tiene ninguno)."""
    if not ids_relevantes:
        return None
    acertados = [i for i in ids_recuperados if i in ids_relevantes]
    return len(acertados) / len(ids_relevantes)


def promediar(valores):
    """Promedio que ignora los None y evita dividir por cero."""
    validos = [v for v in valores if v is not None]
    return sum(validos) / len(validos) if validos else 0.0


def evaluar_recuperacion(retriever, casos, k=3):
    """Corre cada caso contra un retriever y promedia precision y recall."""
    rankings = {c["pregunta"]: [d.id for d in retriever.invoke(c["pregunta"])] for c in casos}
    return evaluar_desde_rankings(rankings, casos, k)


def evaluar_desde_rankings(rankings, casos, k):
    """Calcula las metricas a partir de un ranking ya obtenido por pregunta (sin llamar a la API)."""
    resultados = []
    for caso in casos:
        ids_recuperados = rankings[caso["pregunta"]][:k]
        resultados.append({
            "pregunta": caso["pregunta"],
            "recuperados": ids_recuperados,
            "precision": precision_at_k(ids_recuperados, caso["ids_relevantes"]),
            "recall": recall_at_k(ids_recuperados, caso["ids_relevantes"]),
        })
    precision_promedio = promediar(x["precision"] for x in resultados)
    recall_promedio = promediar(x["recall"] for x in resultados)
    return resultados, precision_promedio, recall_promedio


def obtener_rankings(vectorstore, embeddings, casos, k_max):
    """Un embedding por pregunta (una sola vez) y el ranking de los k_max chunks mas cercanos.
    De ese mismo ranking salen k=3 y k=5, asi no pago dos veces el embedding de cada pregunta."""
    rankings = {}
    for caso in casos:
        vector = embeddings.embed_query(caso["pregunta"])
        docs = vectorstore.similarity_search_by_vector(vector, k=k_max)
        rankings[caso["pregunta"]] = [d.id for d in docs]
    return rankings


def formatear_tabla(resultados, precision_promedio, recall_promedio, k):
    lineas = [f"--- k={k} ---"]
    for r in resultados:
        recall_txt = "n/a " if r["recall"] is None else f"{r['recall']:.2f}"
        lineas.append(f"{r['precision']:.2f}  {recall_txt}  {r['pregunta']}")
    lineas.append(f"promedio -> precision: {precision_promedio:.3f}  recall: {recall_promedio:.3f}")
    return "\n".join(lineas)


if __name__ == "__main__":
    embeddings = crear_embeddings()
    vectorstore = cargar_vectorstore(embeddings=embeddings)

    try:
        rankings = obtener_rankings(vectorstore, embeddings, casos_evaluacion, k_max=5)
    except Exception as error:
        primera_linea = str(error).splitlines()[0][:200] if str(error) else type(error).__name__
        raise SystemExit(f"No se pudo evaluar ({type(error).__name__}): {primera_linea}")

    bloques = []
    for k in (3, 5):
        resultados, p, r = evaluar_desde_rankings(rankings, casos_evaluacion, k)
        bloques.append(formatear_tabla(resultados, p, r, k))

    encabezado = (
        f"Fecha: {date.today().strftime('%d-%m-%Y')}\n"
        f"Configuracion: chunk_size={CHUNK_SIZE}, chunk_overlap={CHUNK_OVERLAP}, "
        f"modelo de embeddings=gemini-embedding-001, casos={len(casos_evaluacion)}\n"
        "Columnas: precision  recall  pregunta (recall n/a = pregunta sin respuesta en el corpus)\n"
    )
    detalle_rankings = "\n".join(
        f"{c['pregunta'][:60]:<62} relevantes={sorted(c['ids_relevantes']) or '-'}  top5={rankings[c['pregunta']]}"
        for c in casos_evaluacion
    )
    texto = encabezado + "\n" + "\n\n".join(bloques) + "\n\nRankings recuperados (top 5):\n" + detalle_rankings + "\n"

    print(texto)
    RUTA_RESULTADOS.write_text(texto, encoding="utf-8")
    print("Resultados guardados en", RUTA_RESULTADOS.name)
