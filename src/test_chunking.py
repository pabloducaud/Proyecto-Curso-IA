# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Pruebo el chunking del corpus de mi detector de duplicidad en cuentas medicas.
# Comparo dos estrategias de chunking sobre el corpus de reglas, sin llamar a ninguna API.
# Ejecutar desde la raiz del proyecto:  python -m src.test_chunking
from pathlib import Path

from langchain_text_splitters import CharacterTextSplitter, RecursiveCharacterTextSplitter

CARPETA_CORPUS = Path(__file__).resolve().parents[1] / "corpus"


def leer_corpus():
    return {
        archivo.name: archivo.read_text(encoding="utf-8").strip()
        for archivo in sorted(CARPETA_CORPUS.glob("*.md"))
    }


def resumir(nombre, chunks):
    largos = [len(c) for c in chunks]
    # Un chunk "cortado" es uno que no termina en punto: quedo una idea a medias.
    cortados = sum(1 for c in chunks if not c.rstrip().endswith((".", ":")))
    print(f"{nombre:<28} chunks={len(chunks):>3}  largo min/max={min(largos)}/{max(largos)}  cortados a mitad de idea={cortados}")


if __name__ == "__main__":
    corpus = leer_corpus()
    textos = list(corpus.values())
    print(f"Corpus: {len(textos)} documentos, {sum(len(t) for t in textos)} caracteres\n")

    for tamano in (250, 400):
        fijo = CharacterTextSplitter(separator="", chunk_size=tamano, chunk_overlap=0)
        recursivo = RecursiveCharacterTextSplitter(chunk_size=tamano, chunk_overlap=int(tamano * 0.15))
        resumir(f"fijo chunk_size={tamano}", [c for t in textos for c in fijo.split_text(t)])
        resumir(f"recursivo chunk_size={tamano}", [c for t in textos for c in recursivo.split_text(t)])
        print()

    # Muestra de un documento largo, para verlo a simple vista
    ejemplo = corpus["nombres_equivalentes.md"]
    print("--- nombres_equivalentes.md, fijo 250 ---")
    for c in CharacterTextSplitter(separator="", chunk_size=250, chunk_overlap=0).split_text(ejemplo):
        print(f"[{len(c)}] {c}")
    print("\n--- nombres_equivalentes.md, recursivo 400 ---")
    for c in RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=60).split_text(ejemplo):
        print(f"[{len(c)}] {c}")
