# Pruebas de gobernanza/rubrica_gate3.py y verificacion/verificar_gate3.py. No ejecutan ninguna fuente: tardarian y dependerian del entorno.
# Prueban las funciones puras con resultados inventados.
from pathlib import Path

from gobernanza import rubrica_gate3 as r
from verificacion import verificar_gate3 as g


def perfectos():
    return {fuente: (1, 1) for fuente in g.FUENTES}


def test_los_pesos_de_la_rubrica_suman_cien():
    assert sum(c["peso"] for c in r.CRITERIOS) == 100
    assert len(r.CRITERIOS) == 8


def test_toda_fuente_de_la_rubrica_tiene_comando_y_viceversa():
    usadas = {f for c in r.CRITERIOS for f in c["fuentes"]}
    usadas |= {f for nc in r.NO_COMPENSABLES for f in nc["fuentes"]}
    assert usadas == set(g.FUENTES)


def test_cada_comando_apunta_a_un_archivo_que_existe():
    for nombre, (orden, _) in g.FUENTES.items():
        for parte in orden:
            if parte.endswith(".py"):
                assert Path(parte).is_file(), f"{nombre}: no existe {parte}"


def test_los_cinco_entregables_existen():
    assert g.entregables_que_faltan() == []
    assert len(r.ENTREGABLES) == 5


def test_leer_cifras_toma_la_cuenta_del_verificador():
    assert g.leer_cifras("6 de 7 comprobaciones cumplidas", 1) == (6, 7)
    assert g.leer_cifras("7 de 7 reglas cumplidas", 0) == (7, 7)
    assert g.leer_cifras("5 de 5 pasos cumplidos en 9 min", 0) == (5, 5)


def test_una_cuenta_completa_con_codigo_de_error_cuenta_como_fallo():
    cumplidas, total = g.leer_cifras("5 de 5 comprobaciones cumplidas", 1)
    assert cumplidas < total


def test_pytest_se_lee_con_sus_passed_y_failed():
    assert g.leer_cifras("2 failed, 176 passed, 3 skipped in 0.8s", 1, es_pytest=True) == (176, 178)


def test_sin_cuenta_manda_el_codigo_de_salida():
    assert g.leer_cifras("texto", 0) == (1, 1)
    assert g.leer_cifras("texto", 1) == (0, 1)


def test_con_toda_la_evidencia_perfecta_suma_cien():
    assert sum(p for _, p, _ in g.puntuar(perfectos())) == 100


def test_una_fuente_a_medias_resta_solo_su_parte():
    resultados = perfectos()
    resultados["readme"] = (4, 8)
    por_id = {c["id"]: p for c, p, _ in g.puntuar(resultados)}
    assert por_id["C7"] == 5 * (0.5 + 1) / 2
    assert por_id["C1"] == 10


def test_un_criterio_sin_evidencia_vale_cero():
    resultados = {f: v for f, v in perfectos().items() if f not in ("readme", "transferencia")}
    por_id = {c["id"]: p for c, p, _ in g.puntuar(resultados)}
    assert por_id["C7"] == 0


def test_un_secreto_expuesto_no_se_compensa_con_el_resto():
    resultados = perfectos()
    resultados["secretos"] = (4, 5)
    fallan = g.no_compensables_que_fallan(resultados)
    assert [nc["id"] for nc, _ in fallan] == ["NC-4"]
    assert g.decidir(95.0, fallan, [])[0] == "NO APRUEBA"


def test_un_servicio_roto_cae_en_dos_no_compensables_a_la_vez():
    resultados = perfectos()
    resultados["servicio"] = (5, 6)
    resultados["demo"] = (7, 8)
    ids = [nc["id"] for nc, _ in g.no_compensables_que_fallan(resultados)]
    assert ids == ["NC-1", "NC-2"]


def test_sin_evidencia_de_un_no_compensable_tambien_falla():
    resultados = perfectos()
    del resultados["secretos"]
    fallan = g.no_compensables_que_fallan(resultados)
    assert "sin evidencia" in fallan[0][1]
    # lo que solo confirma el evaluador no lo decide ningun programa
    assert "NC-3" not in [nc["id"] for nc, _ in fallan]
    assert [i for i, _ in g.confirma_el_evaluador()] == ["NC-3", "NC-4"]


def test_sin_docker_el_mejor_resultado_es_provisional():
    assert g.decidir(100.0, [], ["stack"])[0] == "PROVISIONAL"
    assert g.decidir(100.0, [], [])[0] == "APRUEBA"


def test_bajo_el_umbral_no_aprueba_aunque_no_falle_ningun_no_compensable():
    assert g.decidir(59.9, [], [])[0] == "NO APRUEBA"


def test_la_nota_de_60_puntos_es_4_y_la_de_100_es_7():
    assert g.nota(60) == 4.0
    assert g.nota(100) == 7.0
    assert g.nota(80) == 5.5
    assert g.nota(0) == 1.0


def test_la_primera_causa_junta_las_lineas_de_continuacion():
    salida = "PASA  A -> ok\nFALLA GUION-5 cifras -> dice 1 y hay 2;\n      otra cosa\nPASA  B"
    assert g.primera_causa(salida, 1) == "GUION-5 cifras -> dice 1 y hay 2; otra cosa"


def test_el_informe_dice_lo_que_no_demuestra_incluida_la_latencia_con_gemini():
    filas = g.puntuar(perfectos())
    texto = g.informe("sin Docker", perfectos(), filas, 100.0, [], ("PROVISIONAL", "x"))
    assert "## Lo que este informe no demuestra" in texto
    assert "RNF-01" in texto and "motor real" in texto
    assert "Resultado: PROVISIONAL" in texto
