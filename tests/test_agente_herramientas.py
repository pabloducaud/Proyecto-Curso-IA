# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Pruebas de las herramientas de mi detector de duplicidad en cuentas medicas.
from src.agente_con_herramientas import (
    buscar_prestaciones_equivalentes,
    calcular_diferencia_horas,
    extraer_texto_salida,
)


def test_equivalencia_reconoce_mismo_examen_con_otro_nombre():
    resultado = buscar_prestaciones_equivalentes.invoke(
        {"nombre_a": "Rx tórax", "nombre_b": "Radiografía de tórax"}
    )
    assert resultado.startswith("Sí")


def test_equivalencia_ignora_tildes_y_mayusculas():
    resultado = buscar_prestaciones_equivalentes.invoke(
        {"nombre_a": "TAC DE CEREBRO", "nombre_b": "tomografia computada de encefalo"}
    )
    assert resultado.startswith("Sí")


def test_equivalencia_distingue_prestaciones_distintas():
    resultado = buscar_prestaciones_equivalentes.invoke(
        {"nombre_a": "Hemograma", "nombre_b": "Electrocardiograma"}
    )
    assert resultado.startswith("No hay una equivalencia")


def test_diferencia_horas_dentro_de_la_ventana():
    resultado = calcular_diferencia_horas.invoke(
        {"hora_inicio": "10:00", "hora_fin": "12:00"}
    )
    assert "120 minutos" in resultado
    assert resultado.endswith("sí.")


def test_diferencia_horas_fuera_de_la_ventana():
    resultado = calcular_diferencia_horas.invoke(
        {"hora_inicio": "10:00", "hora_fin": "15:00"}
    )
    assert resultado.endswith("no.")


def test_diferencia_horas_exactamente_cuatro_horas_no_cuenta():
    resultado = calcular_diferencia_horas.invoke(
        {"hora_inicio": "10:00", "hora_fin": "14:00"}
    )
    assert "240 minutos" in resultado
    assert resultado.endswith("no.")


def test_diferencia_horas_formato_invalido_no_lanza_excepcion():
    resultado = calcular_diferencia_horas.invoke(
        {"hora_inicio": "las diez", "hora_fin": "12:00"}
    )
    assert "Formato de hora no válido" in resultado


def test_extraer_texto_salida_acepta_texto_y_lista_de_partes():
    assert extraer_texto_salida("hola") == "hola"
    assert extraer_texto_salida([{"text": "ho"}, {"text": "la"}]) == "hola"
