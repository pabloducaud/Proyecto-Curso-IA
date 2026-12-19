# herramientas/diagnostico.py --fragmentos muestra cada fragmento recuperado con su fuente y su texto (R6 de la lista del curso).
from herramientas import diagnostico


def test_con_fragmentos_muestra_la_fuente_y_el_texto_de_cada_uno(capsys):
    diagnostico.main("Dar paracetamol dos veces en el dia es un cobro duplicado?", fragmentos=True)
    salida = capsys.readouterr().out
    assert "[1] medicamentos_dosis.md:" in salida
    assert "mismo medicamento, la misma dosis y la misma hora" in salida


def test_sin_la_opcion_solo_muestra_la_forma(capsys):
    diagnostico.main("Dar paracetamol dos veces en el dia es un cobro duplicado?")
    salida = capsys.readouterr().out
    assert "ok    buscar -> lista de 1 elemento(s)" in salida
    assert "[1] medicamentos_dosis.md" not in salida


def test_una_pregunta_sin_fragmentos_no_imprime_ninguno(capsys):
    diagnostico.main("Cual es la capital de Francia?", fragmentos=True)
    assert "[1]" not in capsys.readouterr().out
