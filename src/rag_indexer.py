# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Indexo en Chroma las reglas de mi detector de duplicidad de prestaciones en cuentas medicas.
from pathlib import Path

from dotenv import load_dotenv #importa variables de entorno
from langchain_text_splitters import RecursiveCharacterTextSplitter #funcion para dividir (chunking)
from langchain_google_genai import GoogleGenerativeAIEmbeddings #embedding de Gemini
from langchain_chroma import Chroma #Chroma = vector store
from langchain_core.documents import Document

# RAG de mi proyecto: un corpus de reglas de auditoria de cuentas medicas (ficticias),
# un archivo .md por regla en la carpeta corpus/. Cada archivo es una "fuente" que se puede citar.

RAIZ = Path(__file__).resolve().parents[1]
CARPETA_CORPUS = RAIZ / "corpus"
CARPETA_DB = RAIZ / "vectorstore" #ruta absoluta: asi no se crea un indice vacio si ejecuto desde otra carpeta
NOMBRE_COLECCION = "corpus_duplicidad"
MODELO_EMBEDDINGS = "models/gemini-embedding-001"

# Elegido comparando estrategias con src/test_chunking.py: recursivo 400/60 deja 18 chunks
# y solo 1 cortado a mitad de idea (el fijo de 400 deja 6 cortados).
CHUNK_SIZE = 400
CHUNK_OVERLAP = 60


def crear_embeddings():
    load_dotenv()
    return GoogleGenerativeAIEmbeddings(model=MODELO_EMBEDDINGS)


def cargar_corpus(carpeta=CARPETA_CORPUS):
    """Lee cada archivo .md del corpus como un Document con su fuente en la metadata."""
    documentos = []
    for archivo in sorted(Path(carpeta).glob("*.md")):
        texto = archivo.read_text(encoding="utf-8").strip()
        documentos.append(Document(page_content=texto, metadata={"fuente": archivo.name}))
    return documentos


def crear_chunks(documentos, chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP):
    """Divide cada documento y le pone a cada chunk un id predecible: <archivo>_<n>.
    Con ids fijos puedo actualizar o borrar un chunk puntual y etiquetar la evaluacion."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    chunks = []
    for documento in documentos:
        partes = splitter.split_documents([documento]) #cada parte hereda la metadata "fuente"
        base = Path(documento.metadata["fuente"]).stem
        for n, parte in enumerate(partes):
            parte.id = f"{base}_{n}"
            chunks.append(parte)
    return chunks


def verificar_integridad(chunks):
    """Auditar localmente, antes de gastar tokens en embeddings: sin chunks vacios,
    sin ids repetidos, y que cada chunk tenga su fuente."""
    vacios = [c.id for c in chunks if not c.page_content.strip()]
    ids = [c.id for c in chunks]
    sin_fuente = [c.id for c in chunks if not c.metadata.get("fuente")]

    if vacios:
        raise ValueError(f"Se detectaron chunks vacíos: {vacios}")
    if len(ids) != len(set(ids)):
        raise ValueError("Se detectaron ids de chunk repetidos.")
    if sin_fuente:
        raise ValueError(f"Chunks sin metadata 'fuente': {sin_fuente}")

    textos = [c.page_content for c in chunks]
    if len(textos) != len(set(textos)):
        print("Advertencia: hay chunks con el mismo texto.")

    print(f"Integridad OK | Chunks: {len(chunks)} | Caracteres en chunks: {sum(len(t) for t in textos)}")


def cargar_vectorstore(persist_directory=CARPETA_DB, embeddings=None):
    """Abre la carpeta existente del disco para leerla. NO gasta tokens."""
    return Chroma(
        collection_name=NOMBRE_COLECCION,
        embedding_function=embeddings or crear_embeddings(),
        persist_directory=str(persist_directory),
    )


def indexar_corpus(chunks, persist_directory=CARPETA_DB, embeddings=None):
    """Indexacion incremental: solo calcula embeddings de los chunks nuevos o modificados,
    y borra los chunks que ya no existen en el corpus. Correrlo dos veces sin cambios no gasta nada."""
    verificar_integridad(chunks)
    vectorstore = cargar_vectorstore(persist_directory, embeddings)

    existentes = vectorstore.get() #ids, documents y metadatas que ya estan en el indice
    texto_guardado = dict(zip(existentes["ids"], existentes["documents"]))

    por_actualizar = [c for c in chunks if texto_guardado.get(c.id) != c.page_content]
    ids_actuales = {c.id for c in chunks}
    por_borrar = [i for i in texto_guardado if i not in ids_actuales]

    if por_borrar:
        vectorstore.delete(ids=por_borrar)
    if por_actualizar:
        #add_documents con ids existentes los reemplaza (upsert); con ids nuevos los agrega
        vectorstore.add_documents(por_actualizar, ids=[c.id for c in por_actualizar])

    resumen = {
        "nuevos_o_modificados": len(por_actualizar),
        "borrados": len(por_borrar),
        "sin_cambios": len(chunks) - len(por_actualizar),
        "total_en_indice": vectorstore._collection.count(),
    }
    print(f"Indexacion incremental: {resumen}")
    return vectorstore, resumen


def eliminar_por_ids(vectorstore, ids_a_borrar):
    vectorstore.delete(ids=ids_a_borrar)


def inspeccionar_chunks(vectorstore):
    """Lista el id, la fuente y el inicio de cada chunk guardado (sirve para etiquetar la evaluacion)."""
    datos = vectorstore.get()
    print(f"-- INVENTARIO DE CHUNKS EN CHROMA (Total: {len(datos['ids'])}) --")
    for chunk_id, texto, meta in sorted(zip(datos["ids"], datos["documents"], datos["metadatas"])):
        print(f"{chunk_id:<28} {meta.get('fuente', '?'):<28} {texto[:60]}...")


def buscar_similares(vectorstore, pregunta, k=3):
    """Busqueda semantica (por significado, no por palabra exacta).
    En Chroma el score es una DISTANCIA: mientras mas bajo, mas parecido."""
    resultados = vectorstore.similarity_search_with_score(query=pregunta, k=k)
    for i, (doc, score) in enumerate(resultados, start=1):
        print(f"[{i}] distancia={score:.4f}  id={doc.id}  fuente={doc.metadata.get('fuente')}")
    return resultados


#=== Recuperacion con citas ===
PROMPT_TEMPLATE = """Responde la pregunta usando SOLO el contexto de abajo. Cita la \
fuente de cada afirmacion con su numero entre corchetes, como [1]. Si el contexto no \
alcanza para responder, dilo explicitamente en vez de inventar.

Contexto:
{contexto}

Pregunta: {pregunta}

Respuesta:"""


def formatear_contexto(chunks_recuperados):
    """Arma el contexto numerado para el prompt y el mapa numero -> fuente para reconstruir la cita."""
    lineas = []
    citas = {}
    for i, doc in enumerate(chunks_recuperados, start=1):
        #Si el chunk no se indexo con metadata["fuente"], devolvera "desconocida"
        citas[i] = doc.metadata.get("fuente", "desconocida")
        lineas.append(f"[{i}] {doc.page_content}")
    return "\n\n".join(lineas), citas


def construir_prompt(pregunta, vectorstore, k=3):
    """Recupera los k chunks mas relevantes y arma el prompt dinamico con contexto numerado.
    Se reconecta al indice: nunca vuelve a indexar."""
    retriever = vectorstore.as_retriever(search_kwargs={"k": k})
    chunks_recuperados = retriever.invoke(pregunta)
    contexto, citas = formatear_contexto(chunks_recuperados)
    prompt = PROMPT_TEMPLATE.format(contexto=contexto, pregunta=pregunta)
    return prompt, citas, chunks_recuperados


# Uso (desde la raiz del proyecto):
#   python -m src.rag_indexer indexar      -> indexa o actualiza el corpus (gasta embeddings solo de lo nuevo)
#   python -m src.rag_indexer inventario   -> lista los chunks guardados (no gasta tokens)
if __name__ == "__main__":
    import sys

    accion = sys.argv[1] if len(sys.argv) > 1 else "inventario"

    if accion == "indexar":
        chunks = crear_chunks(cargar_corpus())
        vectorstore, _ = indexar_corpus(chunks)
        print(f"Indice persistido en {CARPETA_DB}")
    elif accion == "inventario":
        inspeccionar_chunks(cargar_vectorstore())
    else:
        raise SystemExit("Accion no valida. Usa: indexar o inventario")
