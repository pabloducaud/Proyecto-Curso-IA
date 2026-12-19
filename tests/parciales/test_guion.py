# Pruebas de herramientas/medir_guion.py: cada una parte del guion real y le provoca un fallo para ver que el medidor lo nombra.
import re

from herramientas import medir_guion as m

TEXTO = m.GUION.read_text(encoding="utf-8")
DICE = int(re.search(r"(\d+)\s+pruebas", TEXTO).group(1))


def test_el_guion_del_proyecto_cumple_las_reglas_baratas():
    for regla in (
        m.secciones_y_tiempo,
        m.palabras_por_seccion,
        m.identificadores,
        m.riesgos_mayores,
        m.diapositivas,
        m.demo_coincide,
        m.pendientes_y_secretos,
    ):
        ok, evidencia = regla(TEXTO)
        assert ok, evidencia


def test_una_seccion_que_no_cabe_en_su_tiempo_falla():
    largo = TEXTO.replace("## 2. Arquitectura", "Otra frase de relleno. " * 12 + "\n\n## 2. Arquitectura")
    ok, evidencia = m.palabras_por_seccion(largo)
    assert not ok
    assert "problema" in evidencia


def test_un_tiempo_que_no_suma_cinco_falla():
    ok, evidencia = m.secciones_y_tiempo(TEXTO.replace("## 2. Arquitectura (1.5 min)", "## 2. Arquitectura (2.5 min)"))
    assert not ok
    assert "6" in evidencia


def test_los_minutos_pueden_ser_decimales_y_con_coma():
    ok, _ = m.secciones_y_tiempo(TEXTO.replace("## 4. Demo (1.5 min)", "## 4. Demo (1,5 min)"))
    assert ok


def test_un_identificador_que_no_existe_falla():
    ok, evidencia = m.identificadores(TEXTO + "\nVer D-99.")
    assert not ok
    assert "D-99 no existe" in evidencia


def test_ped_1001_no_se_confunde_con_un_identificador():
    # sin el limite de palabra, "PED-1001" se leeria como la decision D-10
    assert m.citados("El pedido PED-1001 y la decision D-03.") == {"D-03"}


def test_la_parte_de_riesgos_sin_los_de_mayor_residual_falla():
    sin_ellos = TEXTO.replace("R-01", "R-02").replace("R-06", "R-02")
    ok, evidencia = m.riesgos_mayores(sin_ellos)
    assert not ok
    assert "R-01" in evidencia and "R-06" in evidencia


def test_una_cifra_vieja_falla(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: DICE + 1)
    ok, evidencia = m.cifras(TEXTO)
    assert not ok
    assert f"dice {DICE} pruebas y hay {DICE + 1}" in evidencia


def test_las_cifras_vigentes_pasan(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: DICE)
    ok, evidencia = m.cifras(TEXTO)
    assert ok, evidencia


def test_un_guion_sin_cifras_no_pasa_en_vacio():
    ok, _ = m.cifras("Un guion sin numeros.")
    assert not ok


def test_una_tecnologia_que_no_esta_en_el_proyecto_falla():
    ok, evidencia = m.tecnologias(TEXTO + "\nUsamos Redis para el cache.")
    assert not ok
    assert "Redis" in evidencia


def test_demasiadas_diapositivas_fallan():
    filas = "".join(f"| {n} | Demo | Otra |\n" for n in range(6, 10))
    ok, evidencia = m.diapositivas(TEXTO.rstrip("\n") + "\n" + filas)
    assert not ok
    assert "maximo" in evidencia


def test_un_paso_de_la_demo_que_no_coincide_falla():
    cambiado = TEXTO.replace("PASO-3 El análisis de una cuenta", "PASO-3 Otra cosa")
    ok, evidencia = m.demo_coincide(cambiado)
    assert not ok
    assert "PASO-3" in evidencia


def test_un_paso_de_menos_en_el_guion_falla():
    ok, evidencia = m.demo_coincide(TEXTO.replace("- PASO-5 Una falla clara sin modelo\n", ""))
    assert not ok
    assert "4 pasos" in evidencia


def test_un_guion_sin_pasos_no_pasa_en_vacio():
    ok, _ = m.demo_coincide("## 4. Demo (2 min)\nsin lista\n")
    assert not ok


def test_una_marca_de_pendiente_falla():
    ok, _ = m.pendientes_y_secretos(TEXTO + "\n[COMPLETAR] algo")
    assert not ok


def test_el_medidor_no_lee_mi_env_ni_mis_entornos_virtuales():
    leidos = list(m.archivos_de_codigo())
    assert leidos
    assert not any(r.name.startswith(".env") for r in leidos)
    assert not any({"venv", ".venv", "vectorstore"} & set(r.parts) for r in leidos)


def test_una_nota_que_empieza_con_mayor_que_no_cuenta_como_palabras_habladas():
    con_nota = TEXTO.replace("## 2. Arquitectura", "> " + "nota para mi " * 60 + "\n\n## 2. Arquitectura")
    ok, evidencia = m.palabras_por_seccion(con_nota)
    assert ok, evidencia