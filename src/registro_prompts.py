import difflib
import hashlib
import json
from datetime import date
from pathlib import Path

from .logging_rag import PLANTILLA_USUARIO, PROMPT_SISTEMA
from .rag_indexer import PROMPT_TEMPLATE

# Versionado del prompt de mi flujo RAG (Bloque 32). Uso (desde la raiz):  python -m src.registro_prompts
# Las dos versiones son reales: la del Bloque 26 (src/rag_indexer.py) y la del Bloque 31 (src/logging_rag.py).

RAIZ = Path(__file__).resolve().parents[1]
RUTA_REGISTRO = RAIZ / "src" / "prompts" / "registro_prompts.json"


def huella_prompt(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


class RegistroDePrompts:
    def __init__(self):
        self.versiones = []

    def registrar(self, nombre, texto, autor, nota, modelo):
        version = {
            "nombre": nombre,
            "huella": huella_prompt(texto),
            "texto": texto,
            "autor": autor,
            "fecha": date.today().strftime("%d-%m-%Y"),
            "nota": nota,
            "modelo": modelo, #contra que modelo se valido esta version
        }
        self.versiones.append(version)
        return version

    def ultima(self, nombre):
        candidatas = [v for v in self.versiones if v["nombre"] == nombre]
        return candidatas[-1] if candidatas else None

    def buscar(self, huella):
        """Responde: que prompt exacto genero la respuesta que tiene esta huella en sus logs?"""
        return next((v for v in self.versiones if v["huella"] == huella), None)

    def guardar(self, ruta=RUTA_REGISTRO):
        Path(ruta).write_text(json.dumps(self.versiones, indent=2, ensure_ascii=False), encoding="utf-8")


def diff_prompts(anterior, nueva):
    return list(difflib.unified_diff(
        anterior.split(), nueva.split(),
        fromfile="version_anterior", tofile="version_nueva", lineterm="",
    ))


def construir_registro():
    registro = RegistroDePrompts()
    registro.registrar(
        "prompt_rag_auditoria", PROMPT_TEMPLATE, "Pablo Ducaud",
        "version original (Bloque 26): un solo texto, con citas y regla de no inventar",
        "gemini-3.6-flash",
    )
    registro.registrar(
        "prompt_rag_auditoria", PROMPT_SISTEMA + "\n\n" + PLANTILLA_USUARIO, "Pablo Ducaud",
        "separa roles system/human, delimita el contexto con etiquetas y agrega instruccion "
        "anti-inyeccion (Bloque 31)",
        "gemini-3.6-flash",
    )
    return registro


if __name__ == "__main__":
    registro = construir_registro()
    for v in registro.versiones:
        print(v["huella"], "-", v["fecha"], "-", v["nota"])

    v1, v2 = registro.versiones
    print("huellas distintas?", v1["huella"] != v2["huella"])
    print("ultima:", registro.ultima("prompt_rag_auditoria")["huella"])
    # La huella del prompt de sistema es la que aparece como "version_prompt" en rag_logs.jsonl
    print("huella del prompt de sistema (campo version_prompt de los logs):", huella_prompt(PROMPT_SISTEMA))

    print("\n--- diff entre version 1 y version 2 (primeras 25 lineas) ---")
    for linea in diff_prompts(v1["texto"], v2["texto"])[:25]:
        print(linea)

    registro.guardar()
    print("\nRegistro guardado en", RUTA_REGISTRO.relative_to(RAIZ))
