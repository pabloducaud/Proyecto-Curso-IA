# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Pruebas del registro de latencia y costo de mi detector de duplicidad en cuentas medicas.
import json
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.messages import AIMessage

from src import rag_indexer as rag
from src import registro_rag as reg


@pytest.fixture
def indice_falso(tmp_path):
    embeddings = DeterministicFakeEmbedding(size=16)
    vectorstore, _ = rag.indexar_corpus(rag.crear_chunks(rag.cargar_corpus()), tmp_path, embeddings)
    return vectorstore, embeddings


def modelo_falso(input_tokens=200, output_tokens=40):
    modelo = MagicMock()
    modelo.invoke.return_value = AIMessage(
        content="Respuesta [1].",
        usage_metadata={"input_tokens": input_tokens, "output_tokens": output_tokens,
                        "total_tokens": input_tokens + output_tokens},
    )
    return modelo


def test_registro_tiene_las_claves_y_las_tres_etapas(indice_falso):
    vectorstore, embeddings = indice_falso
    registro = reg.registrar_consulta("pregunta", vectorstore, embeddings, modelo_falso(), "gemini-3.6-flash", k=3)

    assert {"timestamp", "pregunta", "k", "tiempos_ms", "tiempo_total_ms", "tokens"} <= set(registro)
    assert set(registro["tiempos_ms"]) == {"embed_query", "busqueda_vectorial", "generacion"}
    assert all(ms >= 0 for ms in registro["tiempos_ms"].values())
    assert len(registro["chunks_recuperados"]) == 3


def test_subir_k_agranda_el_prompt(indice_falso):
    vectorstore, embeddings = indice_falso
    r3 = reg.registrar_consulta("pregunta", vectorstore, embeddings, modelo_falso(), "gemini-3.6-flash", k=3)
    r6 = reg.registrar_consulta("pregunta", vectorstore, embeddings, modelo_falso(), "gemini-3.6-flash", k=6)

    assert r6["prompt_caracteres"] > r3["prompt_caracteres"]


def test_calcular_costo_usa_tarifas_de_entrada_y_salida():
    tokens = {"input_tokens": 1_000_000, "output_tokens": 1_000_000}
    assert reg.calcular_costo(tokens, "gemini-3.6-flash") == pytest.approx(0.75 + 3.75)


def test_calcular_costo_sin_tokens_o_modelo_desconocido_devuelve_none():
    assert reg.calcular_costo(None, "gemini-3.6-flash") is None
    assert reg.calcular_costo({"input_tokens": 1, "output_tokens": 1}, "otro-modelo") is None


def test_registro_sin_usage_metadata_no_falla(indice_falso):
    vectorstore, embeddings = indice_falso
    modelo = MagicMock()
    modelo.invoke.return_value = AIMessage(content="Respuesta")

    registro = reg.registrar_consulta("pregunta", vectorstore, embeddings, modelo, "gemini-3.6-flash", k=3)

    assert registro["tokens"] is None
    assert registro["costo_usd_generacion"] is None


def test_guardar_agrega_una_linea_json_por_corrida(tmp_path):
    ruta = tmp_path / "registro.jsonl"
    with patch.object(reg, "RUTA_REGISTRO", ruta):
        reg.guardar({"k": 3})
        reg.guardar({"k": 6})

    lineas = ruta.read_text(encoding="utf-8").splitlines()
    assert [json.loads(l)["k"] for l in lineas] == [3, 6]
