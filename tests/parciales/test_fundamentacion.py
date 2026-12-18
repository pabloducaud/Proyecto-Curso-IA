# Pruebas parciales de problemas_de_respaldo (la comprobacion de que la respuesta se apoya en los fragmentos).
from servicio.fundamentacion import problemas_de_respaldo

SIN_INFO = "No encuentro esa informacion en las reglas de duplicidad."
APOYO = [{"fuente": "dia_cama.md", "texto": "Cada dia cama se cobra una sola vez por paciente, en 24 horas."}]


def codigos(respuesta, fragmentos, pregunta=""):
    problemas = problemas_de_respaldo(respuesta, fragmentos, SIN_INFO, pregunta)
    return [codigo for codigo, _ in problemas]


def test_copiar_el_fragmento_no_tiene_problemas():
    assert codigos("Cada dia cama se cobra una sola vez por paciente, en 24 horas [1].", APOYO) == []


def test_una_cifra_que_no_esta_en_el_apoyo_se_detecta():
    assert codigos("Cada dia cama se cobra en 48 horas [1].", APOYO) == ["cifra_inventada"]


def test_la_cita_numerica_no_cuenta_como_cifra():
    assert codigos("Se cobra una sola vez [1] y [2].", APOYO) == []


def test_una_cifra_que_ya_venia_en_la_pregunta_no_es_inventada():
    assert codigos("Si, 3 dias cama en esa fecha serian un duplicado [1].", APOYO, "Cobran 3 dias cama el mismo dia?") == []


def test_un_documento_que_no_se_recupero_se_detecta():
    assert codigos("Se cobra una vez segun reglas_clinicas.pdf [1].", APOYO) == ["fuente_inventada"]


def test_las_cifras_del_nombre_de_un_documento_no_cuentan():
    assert codigos("Se cobra una vez segun reglas_2024.pdf [1].", APOYO) == ["fuente_inventada"]


def test_responder_sin_fragmentos_se_detecta():
    assert codigos("Si, se cobra dos veces [1].", []) == ["sin_respaldo"]


def test_admitir_que_no_hay_informacion_es_correcto():
    assert codigos(SIN_INFO, []) == []


def test_contrato_cada_problema_es_codigo_y_detalle_de_texto():
    problemas = problemas_de_respaldo("Si, 45 dias.", [], SIN_INFO)
    assert problemas
    for problema in problemas:
        assert len(problema) == 2
        assert all(isinstance(parte, str) for parte in problema)


def test_limite_no_ve_una_cifra_escrita_con_letras():
    assert codigos("Se cobra en cuarenta y ocho horas [1].", APOYO) == []


def test_limite_no_ve_una_afirmacion_agregada_sin_cifras():
    assert codigos("Se cobra una sola vez por paciente [1], y la aseguradora paga en el acto.", APOYO) == []
