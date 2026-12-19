# Pruebas de herramientas/ensayo_demo.py: la herramienta con la que ensayo mi demo tambien se prueba, sin arrancar ningun servicio.
from herramientas import ensayo_demo as e

PASO = {"id": "PASO-X", "estado": 200, "contiene": ["30 dias", "manual"]}


def test_un_paso_con_la_respuesta_esperada_pasa():
    ok, _ = e.evaluar(PASO, 200, "Tienes 30 dias, manual.pdf", 0.1)
    assert ok


def test_un_estado_distinto_falla_y_lo_dice():
    ok, evidencia = e.evaluar(PASO, 500, "30 dias manual", 0.1)
    assert not ok
    assert "500" in evidencia and "200" in evidencia


def test_un_texto_que_falta_falla_y_lo_nombra():
    ok, evidencia = e.evaluar(PASO, 200, "Tienes 30 dias", 0.1)
    assert not ok
    assert "manual" in evidencia


def test_una_respuesta_lenta_falla():
    ok, evidencia = e.evaluar(PASO, 200, "30 dias manual", e.TOPE_DE_RESPUESTA + 1)
    assert not ok
    assert "tope" in evidencia


def test_si_el_servicio_no_arranca_ningun_paso_pasa_en_vacio():
    resultados, _, _ = e.ensayar({"con_modelo": None, "sin_modelo": None})
    assert len(resultados) == len(e.PASOS)
    assert not any(ok for _, _, ok, _ in resultados)


def test_hablar_mas_de_la_cuenta_no_cabe():
    ok, _ = e.tiempo(habla=70, servicio=0.0)
    assert not ok
    ok, _ = e.tiempo(habla=40, servicio=0.0)
    assert ok


def test_la_demo_real_cabe_en_su_minuto_y_medio_con_el_teclado_incluido():
    habla = sum(e.segundos_de_habla(p) for p in e.PASOS)
    ok, evidencia = e.tiempo(habla, 0.0)
    assert ok, evidencia


def test_cada_paso_trae_lo_que_el_ensayo_necesita():
    ids = [p["id"] for p in e.PASOS]
    assert len(ids) == len(set(ids)) == 5
    for p in e.PASOS:
        assert p["servidor"] in e.PUERTOS
        assert p["dices"] and p["contiene"] and p["peticion"]["ruta"].startswith("/")


def test_la_copia_sin_modelo_usa_el_motor_real_y_sin_claves_aunque_exista_un_env():
    entorno = e.entorno_de("sin_modelo")
    assert entorno["MODO_SIMULADO"] == "0"
    # cadena vacia y no ausente: si faltara, mi archivo .env repondria la clave
    assert entorno["GEMINI_API_KEY"] == "" and entorno["GOOGLE_API_KEY"] == ""
    assert e.entorno_de("con_modelo")["MODO_SIMULADO"] == "1"


def test_el_respaldo_cambia_de_huella_si_cambia_una_respuesta():
    registros = [[200, "a"] for _ in e.PASOS]
    otros = [[200, "a"] for _ in e.PASOS]
    otros[3] = [200, "b"]
    assert e.huella(registros) == e.huella(list(registros))
    assert e.huella(registros) != e.huella(otros)


def test_contrato_el_respaldo_nombra_los_cinco_pasos():
    texto = e.documento([[200, "x"] for _ in e.PASOS])
    for p in e.PASOS:
        assert f"## {p['id']} {p['titulo']}" in texto
    assert "Huella del respaldo:" in texto
