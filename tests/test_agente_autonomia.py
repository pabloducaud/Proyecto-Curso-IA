# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Pruebas del agente auditor de mi detector de duplicidad en cuentas medicas.
import copy
import json
import time
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from src import agente_con_memoria as agente


@pytest.fixture(autouse=True)
def estado_limpio():
    # Cada prueba parte con las cuentas originales, sin aprobaciones ni historiales previos.
    agente.CUENTAS.clear()
    agente.CUENTAS.update(copy.deepcopy(agente.CUENTAS_INICIALES))
    agente.registro_aprobaciones.clear()
    agente.historiales.clear()
    yield


ARGS = {
    "numero_cuenta": "CTA-1001",
    "prestacion": "Rx tórax",
    "motivo": "misma prestación que Radiografía de tórax",
}


# ================= SUPERVISION HUMANA =================
def test_anular_con_aprobacion_modifica_la_cuenta_y_deja_registro():
    with patch("src.agente_con_memoria.esperar_aprobacion", return_value=True):
        resultado = agente.anular_prestacion_duplicada.invoke(ARGS)

    assert "anulada" in resultado
    assert all("Rx tórax" not in p for p in agente.CUENTAS["CTA-1001"])
    assert agente.registro_aprobaciones[0]["aprobado"] is True


def test_anular_sin_aprobacion_no_modifica_la_cuenta_y_deja_registro():
    with patch("src.agente_con_memoria.esperar_aprobacion", return_value=False):
        resultado = agente.anular_prestacion_duplicada.invoke(ARGS)

    assert "NO aprobada" in resultado
    assert "Rx tórax 08:15" in agente.CUENTAS["CTA-1001"]
    assert agente.registro_aprobaciones[0]["aprobado"] is False


def test_anular_prestacion_inexistente_no_pide_aprobacion():
    args = {**ARGS, "prestacion": "Resonancia"}
    with patch("src.agente_con_memoria.esperar_aprobacion") as pedir:
        resultado = agente.anular_prestacion_duplicada.invoke(args)

    assert "no aparece" in resultado
    pedir.assert_not_called()
    assert agente.registro_aprobaciones == []


def test_anular_cuenta_inexistente_no_pide_aprobacion():
    args = {**ARGS, "numero_cuenta": "CTA-9999"}
    with patch("src.agente_con_memoria.esperar_aprobacion") as pedir:
        resultado = agente.anular_prestacion_duplicada.invoke(args)

    assert "No se encontró la cuenta" in resultado
    pedir.assert_not_called()


# ================= ESPERA DE APROBACION =================
def test_esperar_aprobacion_acepta_solo_la_letra_s():
    with patch("builtins.input", return_value="S"):
        assert agente.esperar_aprobacion("¿Aprobar? ", tiempo_limite_segundos=2) is True


def test_esperar_aprobacion_acepta_si_con_y_sin_tilde():
    for texto in ("si", "Sí", " SI "):
        with patch("builtins.input", return_value=texto):
            assert agente.esperar_aprobacion("¿Aprobar? ", tiempo_limite_segundos=2) is True


def test_esperar_aprobacion_enter_vacio_es_rechazo():
    with patch("builtins.input", return_value=""):
        assert agente.esperar_aprobacion("¿Aprobar? ", tiempo_limite_segundos=2) is False


def test_esperar_aprobacion_rechaza_otra_respuesta():
    with patch("builtins.input", return_value="n"):
        assert agente.esperar_aprobacion("¿Aprobar? ", tiempo_limite_segundos=2) is False


def test_esperar_aprobacion_sin_respuesta_a_tiempo_deniega():
    with patch("builtins.input", side_effect=lambda mensaje: time.sleep(0.5)):
        assert agente.esperar_aprobacion("¿Aprobar? ", tiempo_limite_segundos=0.05) is False


# ================= TRAZAS =================
def test_registrar_traza_guarda_una_linea_json_con_la_herramienta_usada(tmp_path):
    ruta = tmp_path / "trazas.jsonl"
    accion = SimpleNamespace(tool="consultar_cuenta", tool_input={"numero_cuenta": "CTA-1001"})
    resultado = {
        "intermediate_steps": [(accion, "Cuenta CTA-1001: ...")],
        "output": "Respuesta final",
    }

    with patch("src.agente_con_memoria.RUTA_TRAZAS", ruta):
        agente.registrar_traza("sesion_x", "Revisa la cuenta", resultado)

    lineas = ruta.read_text(encoding="utf-8").splitlines()
    registro = json.loads(lineas[0])
    assert len(lineas) == 1
    assert registro["session_id"] == "sesion_x"
    assert registro["acciones"][0]["herramienta"] == "consultar_cuenta"
    assert registro["respuesta_final"]["len"] == len("Respuesta final")
    # Gobernanza: ningun texto en claro en la traza.
    assert "Respuesta final" not in lineas[0]
    assert "Revisa la cuenta" not in lineas[0]
    assert "CTA-1001" not in lineas[0]


def test_registrar_traza_sin_pasos_intermedios_no_falla(tmp_path):
    ruta = tmp_path / "trazas.jsonl"
    with patch("src.agente_con_memoria.RUTA_TRAZAS", ruta):
        agente.registrar_traza("sesion_x", "Hola", {"output": "Hola"})

    registro = json.loads(ruta.read_text(encoding="utf-8"))
    assert registro["acciones"] == []


# ================= MEMORIA =================
def test_historiales_de_dos_sesiones_no_se_mezclan():
    historial_a = agente.obtener_historial("sesion_a")
    historial_b = agente.obtener_historial("sesion_b")

    historial_a.add_user_message("pregunta de la sesión A")

    assert len(historial_a.messages) == 1
    assert len(historial_b.messages) == 0
    assert agente.obtener_historial("sesion_a") is historial_a


# ================= CLASIFICACION DE RIESGO =================
def test_todas_las_herramientas_tienen_descripcion_para_el_modelo():
    for herramienta in agente.herramientas:
        assert len(herramienta.description) > 30
