# Pruebas de las guardias de contrato en las fronteras de la cadena.
import pytest

from servicio import cadena
from servicio.contratos import ContratoIncumplido, Fragmento, exigir


class BuscadorConOtroContrato:
    def buscar(self, pregunta):
        return [{"fuente": "x.md", "contenido": "otro nombre de campo"}]


class ModeloQueDevuelveUnObjeto:
    def generar(self, prompt):
        return {"respuesta": "Una respuesta [1]."}


def test_un_fragmento_correcto_cumple_el_contrato():
    exigir(list[Fragmento], [{"fuente": "x.md", "texto": "Hola."}], "buscar")


def test_un_campo_con_otro_nombre_nombra_al_componente_y_a_los_campos():
    with pytest.raises(ContratoIncumplido) as error:
        exigir(list[Fragmento], [{"fuente": "x.md", "contenido": "Hola."}], "buscar")
    mensaje = str(error.value)
    assert mensaje.startswith("buscar no cumple su contrato")
    assert "0.texto: Field required" in mensaje
    assert "0.contenido: Extra inputs are not permitted" in mensaje


def test_el_mensaje_no_incluye_el_contenido_recibido():
    with pytest.raises(ContratoIncumplido) as error:
        exigir(list[Fragmento], [{"fuente": "x.md", "contenido": "SECRETO"}], "buscar")
    assert "SECRETO" not in str(error.value)


def test_la_cadena_rechaza_un_buscador_con_otro_contrato():
    with pytest.raises(ContratoIncumplido) as error:
        cadena.ejecutar("¿Qué pasa con un insumo repetido?", buscador=BuscadorConOtroContrato())
    assert "buscar" in str(error.value)


def test_la_cadena_rechaza_un_modelo_que_devuelve_un_objeto():
    with pytest.raises(ContratoIncumplido) as error:
        cadena.ejecutar("¿Qué pasa con un insumo repetido?", modelo=ModeloQueDevuelveUnObjeto())
    assert "generar" in str(error.value)
