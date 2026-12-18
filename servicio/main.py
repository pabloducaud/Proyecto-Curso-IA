# Capa HTTP de mi servicio: sin logica de negocio, cada endpoint llama a una funcion de logica.py.
from contextlib import asynccontextmanager

from fastapi import FastAPI

from servicio import config, logica
from servicio.errores import registrar
from servicio.esquemas import Consulta, ErrorRespuesta, Respuesta


@asynccontextmanager
async def ciclo_de_vida(app):
    # al arrancar dejo listo el motor real, asi la primera consulta no tarda el doble
    logica.precalentar()
    yield


app = FastAPI(
    title="Detector de duplicidad de prestaciones",
    version="0.2.0",
    description="Responde preguntas sobre reglas de duplicidad en cuentas medicas, con las fuentes que las respaldan.",
    lifespan=ciclo_de_vida,
)
registrar(app)

ERRORES_CONSULTA = {
    400: {"model": ErrorRespuesta, "description": "Consulta bloqueada por seguridad."},
    422: {"model": ErrorRespuesta, "description": "Entrada invalida."},
    503: {"model": ErrorRespuesta, "description": "Falta configurar la clave del modelo."},
}


@app.get("/salud", tags=["sistema"], summary="Comprobar el servicio")
def salud():
    # informo si hay clave, nunca cual es
    return {
        "estado": "ok",
        "entorno": config.entorno(),
        "modelo": "configurado" if config.modelo_configurado() else "sin clave",
        "motor": logica.motor_activo(),
    }


@app.post(
    "/consulta",
    response_model=Respuesta,
    tags=["consultas"],
    summary="Consultar las reglas de duplicidad",
    responses=ERRORES_CONSULTA,
)
def consultar(consulta: Consulta):
    """Devuelve la respuesta y los documentos de reglas que la respaldan.

    Si las reglas no cubren la pregunta, la respuesta lo dice y la lista de fuentes va vacia.
    """
    texto, fuentes = logica.responder(consulta.pregunta)
    return Respuesta(respuesta=texto, fuentes=fuentes)
