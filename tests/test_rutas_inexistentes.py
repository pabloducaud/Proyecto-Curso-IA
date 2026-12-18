# Una ruta que no existe o un metodo que no se admite deben responder en espanol, con el codigo estable
# y sin repetir lo que envio quien llamo. Antes respondian "Not Found" en ingles.
from fastapi.testclient import TestClient

from servicio.main import app

cliente = TestClient(app, raise_server_exceptions=False)


def test_una_ruta_inexistente_dice_que_no_existe_y_lista_las_operaciones():
    r = cliente.get("/consultas")
    assert r.status_code == 404
    cuerpo = r.json()
    assert cuerpo["codigo"] == "no_encontrado"
    assert "La ruta no existe" in cuerpo["mensaje"]
    for operacion in ("/salud", "/consulta", "/analisis"):
        assert operacion in cuerpo["mensaje"]


def test_el_mensaje_ya_no_viene_en_ingles():
    assert "Not Found" not in cliente.get("/consultas").text


def test_un_metodo_no_permitido_lo_dice_en_espanol():
    r = cliente.get("/consulta")
    assert r.status_code == 405
    assert r.json()["codigo"] == "metodo_no_permitido"
    assert "no admite este metodo" in r.json()["mensaje"]


def test_contrato_el_mensaje_no_repite_la_ruta_recibida():
    ruta = "/ruta-con-datos-de-paciente-12345"
    r = cliente.get(ruta)
    assert r.status_code == 404
    assert "paciente" not in r.text
    assert "12345" not in r.text
