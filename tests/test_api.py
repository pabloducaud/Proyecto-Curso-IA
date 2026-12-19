# Ejecuto mi tabla de casos desde dentro: el cliente de pruebas llama a la app sin servidor ni red.
import pytest
from fastapi.testclient import TestClient

from evaluacion.casos import CASOS, ejecutar_caso
from servicio.main import app

# raise_server_exceptions=False: una excepcion interna se convierte en un 500, como en el servicio real
cliente = TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_caso(caso):
    ok, estado, cuerpo = ejecutar_caso(cliente, caso)
    assert ok, (
        f"{caso['id']}: esperado {caso['estado']} con "
        f"{caso['contiene']!r}, obtenido {estado}: {cuerpo[:80]}"
    )
