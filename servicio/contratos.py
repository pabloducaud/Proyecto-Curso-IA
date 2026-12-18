# Los contratos entre los componentes de mi cadena, escritos como codigo.
# exigir() comprueba un valor contra su contrato y, si no lo cumple, nombra al componente culpable.
from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError


class ContratoIncumplido(Exception):
    """Un componente entrego algo distinto de lo que prometio."""


class Fragmento(BaseModel):
    # extra="forbid": un campo que sobra tambien es un error, y asi el renombre de un campo se lee completo
    model_config = ConfigDict(extra="forbid")

    fuente: str
    texto: str


def exigir(tipo, valor, componente):
    """Compruebo que valor cumple el tipo; si no, lanzo ContratoIncumplido nombrando al componente."""
    try:
        TypeAdapter(tipo).validate_python(valor)
    except ValidationError as error:
        # el mensaje usa la ubicacion y la descripcion del problema, nunca el valor recibido
        problemas = "; ".join(
            f"{'.'.join(str(p) for p in e['loc']) or 'valor'}: {e['msg']}" for e in error.errors()
        )
        raise ContratoIncumplido(f"{componente} no cumple su contrato: {problemas}") from None
