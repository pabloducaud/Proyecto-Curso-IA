# Configuracion de mi servicio, leida desde variables de entorno.
# Nada se lee al importar: la clave se pide solo cuando alguien la necesita, asi el servicio
# arranca y muestra /docs y /salud aunque no haya clave.
import os

from dotenv import load_dotenv

# en mi equipo carga el archivo .env; dentro de un contenedor no existe y las variables llegan por Docker
load_dotenv()


class ConfiguracionIncompleta(Exception):
    """Falta una variable de entorno obligatoria."""


def entorno():
    """Dato de configuracion (no es secreto): tiene valor por omision."""
    return os.environ.get("ENTORNO", "desarrollo")


def modelo_configurado():
    """Dice si hay clave, sin revelar cual es."""
    return bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))


def clave_modelo():
    """Entrega la clave solo cuando se necesita; si falta, falla con un mensaje claro."""
    clave = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not clave:
        raise ConfiguracionIncompleta("Falta la variable de entorno GEMINI_API_KEY.")
    return clave
