# Pruebas parciales del buscador (recuperar). El simulado no necesita ningun doble;
# el de Chroma se prueba con un indice falso que solo guarda lo que recibe.
from langchain_core.documents import Document

from servicio.cadena import BuscadorChroma, BuscadorSimulado


class IndiceFalso:
    """Hace de indice Chroma: guarda como lo configuran y devuelve documentos fijos."""

    def __init__(self, documentos):
        self.documentos = documentos
        self.configuracion = None

    def as_retriever(self, **configuracion):
        self.configuracion = configuracion
        return self

    def invoke(self, pregunta):
        return self.documentos


def test_paracetamol_trae_la_regla_de_medicamentos():
    fragmentos = BuscadorSimulado().buscar("¿Dar paracetamol dos veces es duplicado?")
    assert [f["fuente"] for f in fragmentos] == ["medicamentos_dosis.md"]


def test_una_pregunta_fuera_de_las_reglas_no_trae_nada():
    assert BuscadorSimulado().buscar("¿Cuál es la capital de Francia?") == []


def test_no_distingue_mayusculas():
    assert BuscadorSimulado().buscar("PARACETAMOL") == BuscadorSimulado().buscar("paracetamol")


def test_una_pregunta_con_dos_temas_trae_los_dos_fragmentos_en_orden():
    fragmentos = BuscadorSimulado().buscar("¿Qué riesgo tiene un insumo repetido?")
    assert [f["fuente"] for f in fragmentos] == ["insumos_repetidos.md", "niveles_riesgo.md"]


def test_una_pregunta_con_tilde_encuentra_la_regla_escrita_sin_tilde():
    fragmentos = BuscadorSimulado().buscar("¿Cuántas veces se cobra el día cama?")
    assert [f["fuente"] for f in fragmentos] == ["dia_cama.md"]


def test_radiografia_con_tilde_trae_la_regla_de_nombres_equivalentes():
    fragmentos = BuscadorSimulado().buscar("¿Una radiografía de tórax y un Rx tórax son lo mismo?")
    assert [f["fuente"] for f in fragmentos] == ["nombres_equivalentes.md"]


def test_dias_de_hospitalizacion_traen_la_regla_de_dia_cama():
    fragmentos = BuscadorSimulado().buscar("¿Cuántos días de hospitalización se cobran en la misma fecha?")
    assert [f["fuente"] for f in fragmentos] == ["dia_cama.md"]


def test_hablar_de_hospitalizacion_sin_dias_no_trae_la_regla_de_dia_cama():
    # protege lo que rompio una iteracion descartada: el precio de una cuenta no es una regla de duplicidad
    assert BuscadorSimulado().buscar("¿Cuánto cuesta una cuenta de hospitalización?") == []


def test_el_buscador_de_chroma_pide_k_y_umbral_y_devuelve_fuente_y_texto():
    indice = IndiceFalso([Document(page_content="Texto del fragmento", metadata={"fuente": "dia_cama.md"})])
    fragmentos = BuscadorChroma(indice, k=4, umbral=0.6).buscar("¿día cama?")
    assert indice.configuracion["search_type"] == "similarity_score_threshold"
    assert indice.configuracion["search_kwargs"] == {"k": 4, "score_threshold": 0.6}
    assert fragmentos == [{"fuente": "dia_cama.md", "texto": "Texto del fragmento"}]


def test_el_buscador_de_chroma_sin_resultados_devuelve_lista_vacia():
    assert BuscadorChroma(IndiceFalso([])).buscar("¿Y la pizza?") == []


def test_contrato_cada_fragmento_tiene_fuente_y_texto():
    indice = IndiceFalso([Document(page_content="Texto", metadata={"fuente": "x.md"}), Document(page_content="Otro")])
    resultados = [
        BuscadorSimulado().buscar(pregunta)
        for pregunta in ("paracetamol", "insumo y riesgo", "capital de Francia")
    ]
    resultados.append(BuscadorChroma(indice).buscar("lo que sea"))
    for fragmentos in resultados:
        assert isinstance(fragmentos, list)
        for fragmento in fragmentos:
            assert set(fragmento) == {"fuente", "texto"}
            assert all(isinstance(valor, str) for valor in fragmento.values())
