# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Reviso que mi entorno este listo antes de correr el servicio.
# Uso (desde la raiz):  python -m verificacion.verificar_entorno
# Muestra la version de cada paquete y si la variable esta definida, pero nunca imprime la clave.
import os
import sys
from importlib.metadata import PackageNotFoundError, version

PAQUETES = ["langchain-core", "langchain-chroma", "langchain-google-genai", "langchain-text-splitters",
            "langgraph", "python-dotenv", "requests", "pytest"]
VARIABLES = ["GEMINI_API_KEY"]
INDICE_DIR = "vectorstore"  # carpeta de mi vector store persistido (la crea: python -m src.rag_indexer indexar)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

problemas = []
print("Python:", sys.version.split()[0])
if sys.version_info < (3, 10):
    problemas.append("usar Python 3.10 o superior")

for paquete in PAQUETES:
    try:
        print(f"{paquete}: {version(paquete)}")
    except PackageNotFoundError:
        print(f"{paquete}: NO instalado")
        problemas.append(f"instalar {paquete}")

for nombre in VARIABLES:
    estado = "definida" if os.getenv(nombre) else "FALTA"
    print(f"{nombre}: {estado}")
    if estado == "FALTA":
        problemas.append(f"definir {nombre} en el archivo .env")

if os.path.isdir(INDICE_DIR) and os.listdir(INDICE_DIR):
    print(f"indice en {INDICE_DIR}/: ok")
else:
    print(f"indice en {INDICE_DIR}/: NO existe o esta vacio")
    problemas.append("indexar el corpus: python -m src.rag_indexer indexar")

print()
if problemas:
    print("Pendiente: " + "; ".join(problemas))
    sys.exit(1)
print("Entorno listo para la corrida final")
