# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Compruebo con un solo comando los cuatro criterios no compensables del Gate 2.
# Uso (desde la raiz):  python -m pytest verificacion/test_gate2.py -v
# No llama a la API: uso embeddings y un modelo de prueba sobre mi corpus real y un indice temporal.
import logging

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.messages import AIMessage

# Dato sensible de prueba que NUNCA debe aparecer en los logs
CORREO = "ana.perez@example.com"
PREGUNTA = "¿Dar paracetamol dos veces en el día es un cobro duplicado? Mi correo es " + CORREO


class ModeloDePrueba:
    """Responde citando el contexto [1], igual que le pido al modelo real."""
    def invoke(self, mensajes):
        return AIMessage(content="Segun la regla recuperada, depende de la dosis [1].",
                         usage_metadata={"input_tokens": 300, "output_tokens": 20, "total_tokens": 320})


@pytest.fixture
def vectorstore(tmp_path):
    from src.servicio_rag import asegurar_indice
    vs, _, _ = asegurar_indice(persist_directory=tmp_path / "indice", embeddings=DeterministicFakeEmbedding(size=16))
    return vs


def ejecutar_servicio(pregunta, vs):
    from src.servicio_rag import ejecutar_servicio as servicio
    return servicio(pregunta, vs, ModeloDePrueba())


def crear_supervision():
    from src.servicio_rag import crear_supervision as supervision
    return supervision()


def test_1_pipeline_sin_excepciones(vectorstore):
    respuesta, _ = ejecutar_servicio(PREGUNTA, vectorstore)
    assert respuesta.strip(), "el servicio devolvio una respuesta vacia"


def test_2_respuesta_cita_fuente(vectorstore):
    respuesta, fuentes = ejecutar_servicio(PREGUNTA, vectorstore)
    assert fuentes, "el servicio no devolvio ninguna fuente"
    assert any(f in respuesta for f in fuentes), "la respuesta no menciona su fuente"


def test_3_logs_sin_contenido_crudo(vectorstore, tmp_path, caplog):
    from src.logging_rag import configurar_logging, logger
    archivo = tmp_path / "logs.jsonl"
    configurar_logging(archivo)
    # El logger de mi servicio no propaga al logger raiz: enchufo el captador de pytest a mano.
    logger.addHandler(caplog.handler)
    try:
        with caplog.at_level(logging.DEBUG):
            ejecutar_servicio(PREGUNTA, vectorstore)
    finally:
        logger.removeHandler(caplog.handler)
        logger.handlers = []
    texto_logs = " ".join(r.getMessage() + " " + str(r.__dict__) for r in caplog.records)
    texto_archivo = archivo.read_text(encoding="utf-8")
    assert caplog.records and texto_archivo, "no se registro ningun log: la prueba no comprobaria nada"
    for texto in (texto_logs, texto_archivo):
        assert CORREO not in texto, "un dato sensible aparece en los logs"
        assert PREGUNTA not in texto, "la consulta completa aparece en los logs"


def test_4_supervision_pausa_y_reanuda():
    from langgraph.types import Command
    app, entrada = crear_supervision()
    config = {"configurable": {"thread_id": "test-gate2"}}
    pausado = app.invoke(entrada, config=config)
    assert "__interrupt__" in pausado, "el grafo no se detuvo en el punto de supervision"
    final = app.invoke(Command(resume=True), config=config)
    assert "__interrupt__" not in final, "el grafo sigue pausado despues de reanudar"
    assert final["aprobado"] is True, "la decision no quedo registrada"
