# Pruebas de las funciones de verificacion/verificar_decisiones.py.
from verificacion import verificar_decisiones as v


def test_las_decisiones_se_leen_con_sus_campos():
    decisiones = v.leer_decisiones()
    assert "D-01" in decisiones
    assert decisiones["D-01"]["Estado"] == "vigente"
    assert "LIM-01" in decisiones["D-01"]["Costo"]


def test_una_decision_sin_costo_no_pasa():
    decisiones = {
        f"D-0{i}": {"Estado": "vigente", "Contexto": "x", "Decisión": "x", "Alternativas descartadas": "x"}
        for i in range(1, 6)
    }
    ok, evidencia = v.decisiones_completas(decisiones)
    assert not ok
    assert "Costo" in evidencia


def test_las_limitaciones_se_leen_de_la_tabla():
    filas = v.leer_limitaciones()
    assert filas["LIM-06"]["riesgo"] == "R-09"
    assert "transferencia:T-02" in filas["LIM-06"]["origen"]


def test_toda_limitacion_declarada_esta_registrada():
    ok, evidencia = v.limitaciones_completas(v.leer_limitaciones())
    assert ok, evidencia


def test_una_limitacion_declarada_y_no_registrada_se_nombra():
    filas = v.leer_limitaciones()
    filas.pop("LIM-03")
    ok, evidencia = v.limitaciones_completas(filas)
    assert not ok
    assert "ataques:A-07" in evidencia


def test_un_id_dentro_de_otra_palabra_no_cuenta_como_decision():
    assert v.ID_D.findall("Cuenta PED-1001 y D-03.") == ["D-03"]


def test_el_riesgo_debe_listar_los_origenes_de_la_limitacion(monkeypatch):
    sin_t = [dict(r, limites=["MP-13"]) if r["id"] == "R-09" else r for r in v.riesgos.RIESGOS]
    monkeypatch.setattr(v.riesgos, "RIESGOS", sin_t)
    ok, evidencia = v.limitaciones_utiles(v.leer_limitaciones())
    assert not ok
    assert "T-02" in evidencia
