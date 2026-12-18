# Pruebas parciales de la configuracion. Ninguna lee el entorno real: cada una fija o borra
# las variables que necesita con monkeypatch, con valores falsos, y se deshacen al terminar.
import pytest

from servicio import config


def sin_clave(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)


def test_entorno_por_omision_es_desarrollo(monkeypatch):
    monkeypatch.delenv("ENTORNO", raising=False)
    assert config.entorno() == "desarrollo"


def test_entorno_toma_el_valor_de_la_variable(monkeypatch):
    monkeypatch.setenv("ENTORNO", "produccion")
    assert config.entorno() == "produccion"


def test_sin_clave_el_modelo_no_esta_configurado(monkeypatch):
    sin_clave(monkeypatch)
    assert config.modelo_configurado() is False


def test_con_clave_el_modelo_esta_configurado(monkeypatch):
    sin_clave(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    assert config.modelo_configurado() is True


def test_una_clave_vacia_cuenta_como_ausente(monkeypatch):
    sin_clave(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert config.modelo_configurado() is False


def test_sin_clave_pedirla_falla_nombrando_la_variable(monkeypatch):
    sin_clave(monkeypatch)
    with pytest.raises(config.ConfiguracionIncompleta) as error:
        config.clave_modelo()
    assert "GEMINI_API_KEY" in str(error.value)


def test_contrato_la_clave_es_un_texto_y_no_se_filtra_al_error(monkeypatch):
    sin_clave(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    assert isinstance(config.clave_modelo(), str)
    sin_clave(monkeypatch)
    with pytest.raises(config.ConfiguracionIncompleta) as error:
        config.clave_modelo()
    assert "clave-de-prueba" not in str(error.value)
