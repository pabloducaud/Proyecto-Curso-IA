# Contrato de mi servicio: que entra y que sale. Aqui no hay logica, solo modelos con su documentacion.
import re
from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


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


# ---- Analisis de una cuenta medica (RF-04) ----
class Prestacion(BaseModel):
    # extra="forbid": un campo mal escrito (por ejemplo "horas") se rechaza en vez de ignorarse sin aviso
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    nombre: str = Field(min_length=2, max_length=120, description="Nombre de la prestacion como figura en la cuenta.")
    fecha: date = Field(
        description="Fecha en que se cobro, formato dd-mm-aaaa.",
        examples=["01-12-2026"],
        json_schema_extra={"format": "dd-mm-aaaa", "pattern": r"^\d{2}-\d{2}-\d{4}$"},
    )
    hora: time | None = Field(default=None, description="Hora de la prestacion, formato HH:MM. Si falta, solo se compara la fecha.")
    cantidad: int = Field(default=1, ge=1, le=1000, description="Cantidad cobrada en la linea.")

    @field_validator("fecha", mode="before")
    @classmethod
    def fecha_dd_mm_aaaa(cls, valor):
        # todas las cuentas se cargan con dd-mm-aaaa: acepto solo ese formato (no AAAA-MM-DD ni 1-2-2026)
        if isinstance(valor, str) and re.fullmatch(r"\d{2}-\d{2}-\d{4}", valor.strip()):
            try:
                return datetime.strptime(valor.strip(), "%d-%m-%Y").date()
            except ValueError:
                pass
        # el mensaje no repite lo recibido
        raise ValueError("la fecha debe ser real y tener el formato dd-mm-aaaa")


class Cuenta(BaseModel):
    prestaciones: list[Prestacion] = Field(
        min_length=1,
        max_length=200,
        description="Lineas de la cuenta, de 1 a 200. En los hallazgos cada linea se nombra por su posicion, desde 1.",
    )


class Hallazgo(BaseModel):
    items: list[int] = Field(description="Posiciones (desde 1) de las lineas involucradas.")
    nivel_riesgo: Literal["alto", "medio", "bajo"] = Field(description="Riesgo de devolucion de la cuenta.")
    motivo: str = Field(description="Por que se considera una posible duplicidad.")
    regla: str = Field(description="Documento de reglas en que se apoya el hallazgo.")


class RespuestaAnalisis(BaseModel):
    prestaciones: int = Field(description="Cantidad de lineas analizadas.")
    hallazgos: list[Hallazgo] = Field(description="Posibles duplicidades, las de riesgo alto primero; vacia si no hay.")
