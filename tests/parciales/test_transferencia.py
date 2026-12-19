# Pruebas de las funciones que registran y verifican mi prueba de transferencia.
from herramientas import registrar_transferencia as reg
from gobernanza import transferencia as t
from verificacion import verificar_transferencia as v


def test_la_meta_exige_tiempo_y_cero_preguntas():
    buena = {"llego_a_respuesta": True, "minutos": 30, "preguntas_al_autor": 0}
    assert reg.cumple(buena)
    assert not reg.cumple({**buena, "minutos": 31})
    assert not reg.cumple({**buena, "preguntas_al_autor": 1})
    assert not reg.cumple({**buena, "llego_a_respuesta": False})


def test_las_preguntas_de_cada_pasada_coinciden():
    ok, _ = v.preguntas_coherentes()
    assert ok


def test_una_pregunta_de_mas_se_detecta(monkeypatch):
    pasadas = [dict(t.PASADAS[0], preguntas_al_autor=5)]
    monkeypatch.setattr(t, "PASADAS", pasadas)
    ok, evidencia = v.preguntas_coherentes()
    assert not ok
    assert "pasada 1" in evidencia


def test_un_producto_sin_limitacion_no_pasa(monkeypatch):
    producto = next(o for o in t.OBSERVACIONES if o["causa"] == "producto")
    malo = dict(producto, ref="pendiente")
    monkeypatch.setattr(t, "OBSERVACIONES", [malo])
    ok, evidencia = v.productos_declarados()
    assert not ok
    assert producto["id"] in evidencia


def test_la_huella_cambia_si_cambia_una_observacion(monkeypatch):
    antes = reg.huella()
    cambiada = [dict(t.OBSERVACIONES[0], que_paso="otra cosa")]
    monkeypatch.setattr(t, "OBSERVACIONES", cambiada)
    assert reg.huella() != antes


def test_un_arreglo_anotado_y_no_hecho_no_pasa(monkeypatch):
    inventado = dict(t.OBSERVACIONES[0], verificacion=("docs/api.md", "frase que no existe en ninguna parte"))
    monkeypatch.setattr(t, "OBSERVACIONES", [inventado])
    ok, evidencia = v.arreglos_aplicados()
    assert not ok
    assert "frase que no existe" in evidencia


def test_el_registro_dice_quien_reviso_y_el_limite_del_metodo():
    assert "Pablo Ducaud" in t.LECTOR
    assert "no reemplaza a un lector distinto" in t.METODO
