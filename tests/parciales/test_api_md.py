# Pruebas de herramientas/generar_api_md.py: la herramienta que mantiene al dia mi referencia de la API tambien se prueba.
import os
from pathlib import Path

from evaluacion import ejemplos_api
from herramientas import generar_api_md as g


def test_curl_de_un_get():
    ej = {"metodo": "GET", "ruta": "/salud"}
    assert g.curl(ej) == "curl -s http://127.0.0.1:8000/salud"


def test_curl_de_un_post_lleva_cabecera_y_cuerpo():
    ej = {"metodo": "POST", "ruta": "/consulta", "json": {"a": "é"}}
    orden = g.curl(ej)
    assert "Content-Type: application/json" in orden
    assert "'{\"a\": \"é\"}'" in orden


def test_la_linea_de_python_no_usa_comillas_dobles_dentro_de_la_llamada():
    # PowerShell 5.1 quita las comillas dobles de los argumentos: solo van las dos que envuelven el codigo
    ej = {"metodo": "POST", "ruta": "/consulta", "json": {"pregunta": "hola"}}
    assert g.python_de(ej).count('"') == 2


def test_regla_resume_longitud_formato_y_cantidad():
    assert g.regla({"minLength": 3, "maxLength": 500}) == "3 a 500 caracteres"
    assert g.regla({"minItems": 1, "maxItems": 200}) == "1 a 200 elementos"
    assert "dd" not in g.regla({"pattern": "^PED$"})
    assert "PED" in g.regla({"pattern": "^PED$"})
    assert g.regla({}) == "sin restriccion"


def test_comprobar_detecta_un_documento_viejo(tmp_path, monkeypatch):
    viejo = tmp_path / "api.md"
    viejo.write_text("# otra cosa", encoding="utf-8")
    monkeypatch.setattr(g, "SALIDA", viejo)
    assert g.main(["--comprobar"]) == 1


def test_comprobar_acepta_el_documento_nuevo(tmp_path, monkeypatch):
    nuevo = tmp_path / "api.md"
    monkeypatch.setattr(g, "SALIDA", nuevo)
    assert g.main([]) == 0
    assert g.main(["--comprobar"]) == 0


def test_todas_las_operaciones_tienen_ejemplos():
    assert g.sin_ejemplos(g.app.openapi()) == []


def test_una_operacion_sin_ejemplos_se_nombra(monkeypatch):
    monkeypatch.setattr(g, "EJEMPLOS", g.EJEMPLOS[:1])
    faltan = g.sin_ejemplos(g.app.openapi())
    assert "POST /consulta" in faltan
    assert "POST /analisis" in faltan


def test_el_documento_no_depende_del_equipo(monkeypatch):
    base = g.documento()
    monkeypatch.setenv("GEMINI_API_KEY", "valor-de-prueba")
    monkeypatch.setenv("ENTORNO", "produccion")
    assert g.documento() == base


def test_un_ejemplo_con_entorno_lo_restaura_al_terminar():
    antes = os.environ.get("MODO_SIMULADO")
    with g.con_entorno({"MODO_SIMULADO": "0", "GEMINI_API_KEY": None}):
        assert os.environ["MODO_SIMULADO"] == "0"
    assert os.environ.get("MODO_SIMULADO") == antes


def test_cada_regla_del_analisis_cita_un_documento_del_corpus():
    for documento, nivel, _ in ejemplos_api.REGLAS_ANALISIS:
        assert Path("corpus", documento).is_file(), documento
        assert nivel in ("alto", "medio", "bajo")


def test_cada_codigo_de_error_documentado_existe_en_el_servicio():
    codigo_del_servicio = Path("servicio/errores.py").read_text(encoding="utf-8")
    for codigo, _, _ in ejemplos_api.CODIGOS_ERROR:
        assert codigo in codigo_del_servicio, codigo


def test_el_formato_de_fecha_documentado_es_el_que_el_servicio_exige():
    texto = g.documento()
    assert "dd-mm-aaaa" in texto
    assert "01-12-2026" in texto
