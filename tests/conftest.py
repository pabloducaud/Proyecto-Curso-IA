# Las pruebas de la API usan el motor simulado: no llaman a Gemini ni gastan tokens.
import os

os.environ["MODO_SIMULADO"] = "1"
