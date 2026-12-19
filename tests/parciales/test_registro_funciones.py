# Pruebas parciales de las funciones puras de servicio/registro.py, sin servicio ni red.
import json

from servicio import registro


def test_el_costo_sale_de_los_tokens_y_del_precio_del_modelo():
    # 1000 tokens de entrada a 0.75 USD por millon y 100 de salida a 3.75 USD por millon
    assert registro.costo_estimado("gemini-3.6-flash", 1000, 100) == round((1000 * 0.75 + 100 * 3.75) / 1_000_000, 8)


def test_un_modelo_sin_precio_conocido_no_inventa_un_costo():
    assert registro.costo_estimado("modelo-desconocido", 1000, 100) is None


def test_estimar_tokens_cuenta_cuatro_caracteres_por_token_y_nunca_cero():
    assert registro.estimar_tokens("a" * 40) == 10
    assert registro.estimar_tokens("") == 1


def test_la_huella_es_estable_y_corta_y_no_contiene_el_texto():
    h = registro.huella("una pregunta")
    assert h == registro.huella("una pregunta") and len(h) == 12
    assert "pregunta" not in h and h != registro.huella("otra pregunta")


def test_etapa_mide_en_milisegundos_incluso_si_la_etapa_falla():
    etapas = {}
    try:
        with registro.etapa(etapas, "x"):
            raise ValueError("falla")
    except ValueError:
        pass
    assert isinstance(etapas["x"], float) and etapas["x"] >= 0


def test_escribir_agrega_una_linea_json_por_llamada(tmp_path, monkeypatch):
    monkeypatch.setenv("RUTA_LOGS", str(tmp_path / "a" / "b.jsonl"))
    registro.escribir({"a": 1})
    registro.escribir({"a": 2})
    texto = (tmp_path / "a" / "b.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(x)["a"] for x in texto] == [1, 2]


def test_contrato_la_fecha_tiene_formato_iso_en_utc():
    assert registro.ahora().endswith("Z") and "T" in registro.ahora() and len(registro.ahora()) == 20
