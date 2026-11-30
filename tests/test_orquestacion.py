# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Pruebas de orquestacion de mi detector de duplicidad en cuentas medicas.
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from src.enrutamiento import (
    construir_cadena_con_enrutamiento,
    construir_cadena_devolucion_segura,
    construir_flujo,
    procesar_mensaje_seguro,
)


def test_cadena_devolucion_usa_fallback_ante_fallo_del_modelo():
    def fallar_a_proposito(x):
        raise ConnectionError("simulado")

    cadena_devolucion_falsa = RunnableLambda(fallar_a_proposito)
    cadena_devolucion_segura = construir_cadena_devolucion_segura(
        cadena_devolucion_falsa
    )

    resultado = cadena_devolucion_segura.invoke(
        {"mensaje": "la aseguradora devolvio la cuenta"}
    )

    assert "equipo" in resultado.lower()


def test_procesar_mensaje_seguro_no_propaga_excepciones():
    clasificacion_falsa = MagicMock()
    clasificacion_falsa.side_effect = ConnectionError("simulado")

    cadena_falsa = construir_cadena_con_enrutamiento(
        paso_clasificacion=clasificacion_falsa,
    )

    resultado = procesar_mensaje_seguro(cadena_falsa, "mensaje de prueba")

    assert "no pudimos procesar" in resultado.lower()


def test_flujo_completo_clasifica_y_responde_por_la_ruta_correcta():
    modelo_falso = MagicMock()
    modelo_falso.side_effect = [
        AIMessage(content="revision"),
        AIMessage(content="Hay duplicados, riesgo alto."),
    ]

    flujo = construir_flujo(modelo_falso)
    resultado = flujo.invoke({"mensaje": "revisa esta cuenta"})

    assert modelo_falso.call_count == 2
    assert resultado == "Hay duplicados, riesgo alto."


def test_flujo_completo_responde_algo_si_falla_el_modelo():
    modelo_falso = MagicMock()
    modelo_falso.side_effect = ConnectionError("simulado")

    flujo = construir_flujo(modelo_falso)
    resultado = procesar_mensaje_seguro(flujo, "revisa esta cuenta")

    assert "equipo" in resultado.lower()
