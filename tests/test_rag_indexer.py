# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Pruebas del indexado de reglas de mi detector de duplicidad en cuentas medicas.
import pytest
from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding

from src import rag_indexer as rag


@pytest.fixture
def embeddings_falsos():
    # Vectores de prueba: no gastan cuota ni necesitan red (no entienden significado).
    return DeterministicFakeEmbedding(size=16)


@pytest.fixture
def chunks_corpus():
    return rag.crear_chunks(rag.cargar_corpus())


# ================= CORPUS Y CHUNKING =================
def test_corpus_tiene_al_menos_cinco_documentos_con_fuente():
    documentos = rag.cargar_corpus()
    assert len(documentos) >= 5
    assert all(d.metadata["fuente"].endswith(".md") for d in documentos)


def test_cada_chunk_tiene_id_predecible_y_hereda_su_fuente(chunks_corpus):
    for chunk in chunks_corpus:
        base = chunk.metadata["fuente"].removesuffix(".md")
        assert chunk.id.startswith(base + "_")
    ids = [c.id for c in chunks_corpus]
    assert len(ids) == len(set(ids))


def test_chunks_no_superan_el_tamano_configurado(chunks_corpus):
    assert all(len(c.page_content) <= rag.CHUNK_SIZE for c in chunks_corpus)


def test_verificar_integridad_detecta_chunk_vacio():
    chunks = [Document(page_content="   ", metadata={"fuente": "x.md"}, id="x_0")]
    with pytest.raises(ValueError, match="vacíos"):
        rag.verificar_integridad(chunks)


def test_verificar_integridad_detecta_chunk_sin_fuente():
    chunks = [Document(page_content="texto", metadata={}, id="x_0")]
    with pytest.raises(ValueError, match="fuente"):
        rag.verificar_integridad(chunks)


# ================= INDEXACION PERSISTIDA E INCREMENTAL =================
def test_indice_persiste_y_se_recarga_sin_reindexar(tmp_path, embeddings_falsos, chunks_corpus):
    rag.indexar_corpus(chunks_corpus, tmp_path, embeddings_falsos)

    recargado = rag.cargar_vectorstore(tmp_path, embeddings_falsos)
    assert recargado._collection.count() == len(chunks_corpus)


def test_segunda_indexacion_sin_cambios_no_recalcula_nada(tmp_path, embeddings_falsos, chunks_corpus):
    rag.indexar_corpus(chunks_corpus, tmp_path, embeddings_falsos)
    _, resumen = rag.indexar_corpus(chunks_corpus, tmp_path, embeddings_falsos)

    assert resumen["nuevos_o_modificados"] == 0
    assert resumen["total_en_indice"] == len(chunks_corpus)


def test_indexacion_incremental_actualiza_solo_lo_modificado_y_borra_lo_eliminado(tmp_path, embeddings_falsos):
    original = [
        Document(page_content="regla uno", metadata={"fuente": "a.md"}, id="a_0"),
        Document(page_content="regla dos", metadata={"fuente": "b.md"}, id="b_0"),
    ]
    rag.indexar_corpus(original, tmp_path, embeddings_falsos)

    cambiado = [
        Document(page_content="regla uno", metadata={"fuente": "a.md"}, id="a_0"),          # igual
        Document(page_content="regla tres nueva", metadata={"fuente": "c.md"}, id="c_0"),   # nueva
    ]                                                                                       # b_0 eliminada
    vectorstore, resumen = rag.indexar_corpus(cambiado, tmp_path, embeddings_falsos)

    assert resumen == {"nuevos_o_modificados": 1, "borrados": 1, "sin_cambios": 1, "total_en_indice": 2}
    assert sorted(vectorstore.get()["ids"]) == ["a_0", "c_0"]


# ================= RECUPERACION CON CITAS =================
def test_formatear_contexto_numera_desde_1_y_mapea_fuentes():
    chunks = [
        Document(page_content="texto A", metadata={"fuente": "regla_misma_hora.md"}),
        Document(page_content="texto B", metadata={}),
    ]
    contexto, citas = rag.formatear_contexto(chunks)

    assert contexto == "[1] texto A\n\n[2] texto B"
    assert citas == {1: "regla_misma_hora.md", 2: "desconocida"}


def test_construir_prompt_incluye_pregunta_exacta_k_citas_y_regla_de_no_inventar(
    tmp_path, embeddings_falsos, chunks_corpus
):
    vectorstore, _ = rag.indexar_corpus(chunks_corpus, tmp_path, embeddings_falsos)
    pregunta = "¿Cuándo dos sesiones de kinesiología son duplicadas?"

    prompt, citas, recuperados = rag.construir_prompt(pregunta, vectorstore, k=3)

    assert f"Pregunta: {pregunta}" in prompt
    assert sorted(citas) == [1, 2, 3]
    assert len(recuperados) == 3
    assert "desconocida" not in citas.values()
    assert "dilo explicitamente en vez de inventar" in prompt
