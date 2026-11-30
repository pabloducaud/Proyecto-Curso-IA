# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Pruebas de la evaluacion del RAG de mi detector de duplicidad en cuentas medicas.
from types import SimpleNamespace

from src import evaluador_rag as ev
from src import rag_indexer as rag


def test_precision_y_recall_del_ejemplo_de_la_leccion():
    assert ev.precision_at_k(["doc2", "doc0", "doc4"], {"doc0"}) == 1 / 3
    assert ev.recall_at_k(["doc2", "doc0", "doc4"], {"doc0"}) == 1.0


def test_casos_borde_no_dividen_por_cero():
    assert ev.precision_at_k([], {"doc0"}) == 0.0
    assert ev.recall_at_k(["doc0"], set()) is None
    assert ev.promediar([None, None]) == 0.0


def test_promedio_ignora_casos_sin_relevantes():
    assert ev.promediar([1.0, None, 0.0]) == 0.5


def test_subir_k_nunca_baja_el_recall():
    rankings = {"p": ["x", "a", "y", "z", "b"]}
    casos = [{"pregunta": "p", "ids_relevantes": {"a", "b"}}]

    _, _, r3 = ev.evaluar_desde_rankings(rankings, casos, k=3)
    _, _, r5 = ev.evaluar_desde_rankings(rankings, casos, k=5)

    assert (r3, r5) == (0.5, 1.0)


def test_subir_k_baja_la_precision_si_no_aparecen_relevantes_nuevos():
    # Con un solo relevante ya en el puesto 1, cada puesto extra suma ruido.
    rankings = {"p": ["a", "x", "y", "z", "w"]}
    casos = [{"pregunta": "p", "ids_relevantes": {"a"}}]

    _, p3, _ = ev.evaluar_desde_rankings(rankings, casos, k=3)
    _, p5, _ = ev.evaluar_desde_rankings(rankings, casos, k=5)

    assert p5 < p3


def test_subir_k_puede_subir_la_precision_si_aparece_otro_relevante():
    # Caso que muestra que "subir k baja la precision" no es una regla absoluta.
    rankings = {"p": ["x", "a", "y", "z", "b"]}
    casos = [{"pregunta": "p", "ids_relevantes": {"a", "b"}}]

    _, p3, _ = ev.evaluar_desde_rankings(rankings, casos, k=3)
    _, p5, _ = ev.evaluar_desde_rankings(rankings, casos, k=5)

    assert p5 > p3


def test_evaluar_recuperacion_usa_los_ids_del_retriever():
    class RetrieverFalso:
        def invoke(self, pregunta):
            return [SimpleNamespace(id="doc0"), SimpleNamespace(id="doc9")]

    casos = [{"pregunta": "q", "ids_relevantes": {"doc0"}}]
    resultados, p, r = ev.evaluar_recuperacion(RetrieverFalso(), casos, k=2)

    assert resultados[0]["recuperados"] == ["doc0", "doc9"]
    assert (p, r) == (0.5, 1.0)


def test_todos_los_ids_etiquetados_existen_en_el_corpus():
    # Una etiqueta mal escrita daria recall 0 sin ningun error: lo verifico contra los chunks reales.
    ids_corpus = {c.id for c in rag.crear_chunks(rag.cargar_corpus())}
    etiquetados = set().union(*(c["ids_relevantes"] for c in ev.casos_evaluacion))
    assert etiquetados <= ids_corpus


def test_conjunto_de_evaluacion_tiene_entre_8_y_15_casos_y_uno_sin_respuesta():
    assert 8 <= len(ev.casos_evaluacion) <= 15
    assert any(not c["ids_relevantes"] for c in ev.casos_evaluacion)
