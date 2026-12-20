# Todos mis errores salen con la misma forma: codigo estable, mensaje legible y, si aplica, la lista de campos.
import logging

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.exceptions import HTTPException as StarletteHTTPException

from servicio.config import ConfiguracionIncompleta
from servicio.contratos import ContratoIncumplido
from servicio.seguridad import IntentoDeInyeccionError

# en el servidor guardo que fallo; al cliente nunca le doy el detalle interno
logger = logging.getLogger("servicio")
CODIGOS = {404: "no_encontrado", 405: "metodo_no_permitido"}


def error(estado, codigo, mensaje, **extra):
    contenido = {"codigo": codigo, "mensaje": mensaje, **extra}
    return JSONResponse(status_code=estado, content=contenido)


def operaciones(request):
    """Las rutas de la API, leidas de la propia aplicacion para que el mensaje no quede viejo."""
    return ", ".join(sorted(r.path for r in request.app.routes if isinstance(r, APIRoute)))


async def error_http(request, exc: StarletteHTTPException):
    codigo = CODIGOS.get(exc.status_code, f"http_{exc.status_code}")
    # en 404 y 405 el texto de la libreria viene en ingles ("Not Found") y no ayuda: lo reemplazo por uno
    # que dice que paso y que rutas existen. No repito la ruta recibida, porque es texto de quien llama.
    if exc.status_code == 404:
        mensaje = f"La ruta no existe. Las operaciones son: {operaciones(request)}."
    elif exc.status_code == 405:
        mensaje = "La ruta existe, pero no admite este metodo."
    else:
        mensaje = str(exc.detail)
    return error(exc.status_code, codigo, mensaje)


async def entrada_invalida(request, exc: RequestValidationError):
    campos = []
    for e in exc.errors():
        # loc trae ('body', 'pregunta'); quito la zona y descarto posiciones numericas (cuerpo que no es JSON)
        partes = [p for p in e["loc"][1:] if isinstance(p, str)]
        # privacidad: no copio e["input"], porque una consulta podria traer datos de pacientes
        campos.append({"campo": ".".join(partes) or "cuerpo", "problema": e["msg"]})
    return error(422, "entrada_invalida", "La peticion no cumple el formato esperado.", campos=campos)


async def consulta_bloqueada(request, exc: IntentoDeInyeccionError):
    # en el registro del servidor (lo que muestra docker compose logs) dejo las reglas que saltaron, nunca el texto;
    # la pregunta completa queda solo en logs/bloqueadas.jsonl
    reglas = ",".join(getattr(exc, "reglas", [])) or "sin_detalle"
    logger.warning("consulta bloqueada por posible inyeccion de prompt en %s reglas=%s", request.url.path, reglas)
    return error(400, "consulta_bloqueada", str(exc))


async def configuracion_incompleta(request, exc: ConfiguracionIncompleta):
    # el mensaje solo dice que variable falta, nunca su valor
    logger.warning("configuracion incompleta al atender %s", request.url.path)
    return error(503, "configuracion_incompleta", str(exc))


async def error_interno(request, exc: Exception):
    # un incumplimiento de contrato nombra al componente y a los campos, pero nunca el valor recibido,
    # asi que es seguro escribirlo completo; de cualquier otra excepcion solo guardo el tipo
    detalle = str(exc) if isinstance(exc, ContratoIncumplido) else type(exc).__name__
    logger.error("error interno en %s %s: %s", request.method, request.url.path, detalle)
    return error(500, "error_interno", "Ocurrio un error inesperado.")


def registrar(app):
    app.add_exception_handler(RequestValidationError, entrada_invalida)
    app.add_exception_handler(StarletteHTTPException, error_http)
    app.add_exception_handler(IntentoDeInyeccionError, consulta_bloqueada)
    app.add_exception_handler(ConfiguracionIncompleta, configuracion_incompleta)
    app.add_exception_handler(Exception, error_interno)
