# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Pruebas del enrutamiento de mi detector de duplicidad en cuentas medicas.
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage
from src.enrutamiento import (
    construir_cadena_con_enrutamiento,
    construir_paso_clasificacion,
)


def test_enrutamiento_va_a_cadena_revision():
    clasificacion_falsa = MagicMock()
    clasificacion_falsa.return_value = "revision"
    cadena_revision_falsa = MagicMock()
    cadena_revision_falsa.return_value = "respuesta de revision"

    cadena = construir_cadena_con_enrutamiento(
        paso_clasificacion=clasificacion_falsa,
        cadena_revision=cadena_revision_falsa,
    )
    resultado = cadena.invoke({"mensaje": "revisa esta cuenta"})

    assert cadena_revision_falsa.called
    assert resultado == "respuesta de revision"


def test_enrutamiento_va_a_cadena_devolucion():
    clasificacion_falsa = MagicMock()
    clasificacion_falsa.return_value = "devolucion"
    cadena_devolucion_falsa = MagicMock()
    cadena_devolucion_falsa.return_value = "respuesta de devolucion"

    cadena = construir_cadena_con_enrutamiento(
        paso_clasificacion=clasificacion_falsa,
        cadena_devolucion=cadena_devolucion_falsa,
    )
    resultado = cadena.invoke({"mensaje": "la aseguradora devolvio la cuenta"})

    assert cadena_devolucion_falsa.called
    assert resultado == "respuesta de devolucion"


def test_enrutamiento_usa_default_ante_categoria_desconocida():
    clasificacion_falsa = MagicMock()
    clasificacion_falsa.return_value = "categoria_inventada"
    cadena_consulta_falsa = MagicMock()
    cadena_consulta_falsa.return_value = "respuesta por defecto"

    cadena = construir_cadena_con_enrutamiento(
        paso_clasificacion=clasificacion_falsa,
        cadena_consulta=cadena_consulta_falsa,
    )
    resultado = cadena.invoke({"mensaje": "mensaje ambiguo"})

    assert cadena_consulta_falsa.called
    assert resultado == "respuesta por defecto"


def test_clasificacion_normaliza_antes_de_comparar():
    modelo_falso = MagicMock()
    modelo_falso.return_value = AIMessage(content=" Revision \n")

    resultado = construir_paso_clasificacion(modelo_falso).invoke(
        {"mensaje": "algo sobre una cuenta"}
    )

    assert resultado == "revision"
