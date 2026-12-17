# Contrato de mi servicio: que entra y que sale. Aqui no hay logica, solo modelos con su documentacion.
from pydantic import BaseModel, ConfigDict, Field


class Consulta(BaseModel):
    # recorta los espacios del inicio y del final antes de validar: "   " queda vacia y se rechaza
    model_config = ConfigDict(str_strip_whitespace=True)

    pregunta: str = Field(
        min_length=3,
        max_length=500,
        description="Pregunta sobre reglas de duplicidad de prestaciones, entre 3 y 500 caracteres.",
        examples=["¿Dar paracetamol dos veces en el día es un cobro duplicado?"],
    )


class Respuesta(BaseModel):
    respuesta: str = Field(description="Texto de la respuesta.")
    fuentes: list[str] = Field(
        description="Documentos de reglas que respaldan la respuesta; vacia si las reglas no cubren la pregunta."
    )


class CampoInvalido(BaseModel):
    campo: str = Field(description="Campo que no cumple la regla.")
    problema: str = Field(description="Que regla incumple.")


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Codigo estable del error, pensado para comparar desde un programa.")
    mensaje: str = Field(description="Explicacion legible del error.")
    campos: list[CampoInvalido] | None = Field(default=None, description="Detalle por campo, si aplica.")
