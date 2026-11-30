# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Pruebas de mi cadena de tres pasos para detectar duplicidades en cuentas medicas.
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage
from src.cadena_tres_pasos import construir_cadena


def test_cadena_conecta_los_tres_pasos():
    modelo_falso = MagicMock()
    modelo_falso.side_effect = [
        AIMessage(content="Radiografía de tórax 08:10\nRx tórax 08:15"),
        AIMessage(content="Radiografía de tórax y Rx tórax: mismo examen"),
        AIMessage(content="Hay duplicados, riesgo alto de devolución."),
    ]
    cadena = construir_cadena(modelo_falso)

    resultado = cadena.invoke({"cuenta": "cuenta de prueba"})

    assert modelo_falso.call_count == 3
    assert "riesgo alto" in resultado


def test_cadena_pasa_la_salida_de_un_paso_al_siguiente():
    modelo_falso = MagicMock()
    modelo_falso.side_effect = [
        AIMessage(content="LISTA_PASO_1"),
        AIMessage(content="HALLAZGOS_PASO_2"),
        AIMessage(content="resumen final"),
    ]
    cadena = construir_cadena(modelo_falso)

    cadena.invoke({"cuenta": "cuenta de prueba"})

    # Cada llamada al modelo debe haber recibido lo que produjo la anterior.
    segunda_entrada = modelo_falso.call_args_list[1].args[0].to_string()
    tercera_entrada = modelo_falso.call_args_list[2].args[0].to_string()
    assert "LISTA_PASO_1" in segunda_entrada
    assert "HALLAZGOS_PASO_2" in tercera_entrada
