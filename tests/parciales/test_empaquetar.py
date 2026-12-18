# Pruebas parciales de empaquetar. Los fragmentos se escriben a mano en cada prueba.
from servicio.cadena import empaquetar
from servicio.prompts import SIN_INFORMACION

A = {"fuente": "medicamentos_dosis.md", "texto": "Texto A."}
B = {"fuente": "niveles_riesgo.md", "texto": "Texto B."}
OTRO_DE_A = {"fuente": "medicamentos_dosis.md", "texto": "Otro texto de A."}


def test_devuelve_el_texto_y_los_documentos_que_cito():
    texto, fuentes = empaquetar("Una respuesta [2].", [A, B])
    assert texto == "Una respuesta [2]."
    assert fuentes == ["niveles_riesgo.md"]


def test_no_repite_las_fuentes():
    _, fuentes = empaquetar("Dos citas del mismo documento [1][2].", [A, OTRO_DE_A])
    assert fuentes == ["medicamentos_dosis.md"]


def test_ignora_las_citas_que_no_corresponden_a_ningun_fragmento():
    _, fuentes = empaquetar("Cito [1] y tambien [9].", [A])
    assert fuentes == ["medicamentos_dosis.md"]


def test_si_el_texto_no_cita_nada_responde_sin_informacion():
    assert empaquetar("Una respuesta sin citas.", [A, B]) == (SIN_INFORMACION, [])


def test_sin_fragmentos_responde_sin_informacion():
    assert empaquetar("Cito [1].", []) == (SIN_INFORMACION, [])


def test_contrato_texto_y_lista_de_fuentes_en_texto():
    casos = [("Con cita [1].", [A]), ("Sin cita.", [A]), ("Cito [1][2].", [A, B]), ("", [])]
    for texto_modelo, fragmentos in casos:
        texto, fuentes = empaquetar(texto_modelo, fragmentos)
        assert isinstance(texto, str)
        assert isinstance(fuentes, list)
        assert all(isinstance(f, str) for f in fuentes)
