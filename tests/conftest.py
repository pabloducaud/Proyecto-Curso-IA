# Las pruebas de la API usan el motor simulado: no llaman a Gemini ni gastan tokens.
import os
import tempfile

os.environ["MODO_SIMULADO"] = "1"
# el registro de consultas de las pruebas va a una carpeta temporal: no ensucia logs/ del repositorio
os.environ["RUTA_LOGS"] = os.path.join(tempfile.mkdtemp(prefix="logs_pruebas_"), "consultas.jsonl")
