# La cadena de mi servicio, separada en componentes que puedo probar uno por uno:
#   buscar (recuperar) -> filtrar_fragmentos -> construir_prompt -> generar (modelo) -> empaquetar
# Cada componente recibe y devuelve algo con una forma fija (su contrato, ver contratos.py).
# Hay dos buscadores y dos modelos con la misma interfaz: los simulados no usan red ni clave
# y los reales usan mi indice Chroma y Gemini.
import logging
import re
import unicodedata

from servicio import registro
from servicio.contratos import Fragmento, exigir
from servicio.fundamentacion import problemas_de_respaldo
from servicio.prompts import PROMPT_RAG, SIN_INFORMACION, SISTEMA_RAG
from servicio.seguridad import filtrar_fragmentos, limpiar_salida, validar_pregunta

logger = logging.getLogger("servicio")

# Reglas del buscador simulado: son la version corta de mi corpus, en memoria.
# Cada regla apunta a un archivo real de corpus/ y lleva las palabras que la activan.
REGLAS = [
    {
        "fuente": "medicamentos_dosis.md",
        "palabras": ("paracetamol", "medicament", "dosis"),
        "texto": "Un medicamento repetido el mismo dia no es duplicado si cada linea es una dosis en un "
        "horario distinto; solo lo es con el mismo medicamento, la misma dosis y la misma hora.",
    },
    {
        "fuente": "nombres_equivalentes.md",
        "palabras": ("equivalente", "hemograma", "ecg", "electrocardiograma", "radiografia"),
        "texto": "Dos nombres distintos pueden ser la misma prestacion, por ejemplo Electrocardiograma y ECG: "
        "se decide con el catalogo de equivalencias y no con la coincidencia exacta de palabras.",
    },
    {
        "fuente": "insumos_repetidos.md",
        "palabras": ("insumo", "guante", "jeringa", "gasa"),
        "texto": "Un insumo repetido es posible duplicado solo si coinciden el insumo, la cantidad y la hora.",
    },
    {
        "fuente": "dia_cama.md",
        "palabras": ("dia cama", "dias cama", "dia de hospitalizacion", "dias de hospitalizacion"),
        "texto": "Cada dia cama se cobra una sola vez por paciente: dos lineas de dia cama en la misma fecha "
        "son un duplicado de riesgo alto.",
    },
    {
        "fuente": "niveles_riesgo.md",
        "palabras": ("riesgo",),
        "texto": "El riesgo de devolucion es alto si la duplicidad es evidente, medio si depende de una "
        "interpretacion y bajo si el monto es pequeno.",
    },
]


def sin_tildes(texto):
    """Quito las tildes para que 'día' y 'dia' se busquen igual. Las palabras de REGLAS van sin tilde."""
    descompuesto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")


class BuscadorSimulado:
    """Busca por palabras clave en REGLAS. Sin red ni clave."""

    nombre = "simulado"

    def buscar(self, pregunta):
        consulta = sin_tildes(pregunta.lower())
        return [
            {"fuente": r["fuente"], "texto": r["texto"]}
            for r in REGLAS
            if any(palabra in consulta for palabra in r["palabras"])
        ]


class BuscadorChroma:
    """Busca en mi indice Chroma y se queda con los fragmentos de relevancia suficiente."""

    nombre = "chroma"

    def __init__(self, vectorstore, k=3, umbral=0.5):
        self.vectorstore = vectorstore
        self.k = k
        self.umbral = umbral

    def buscar(self, pregunta):
        recuperador = self.vectorstore.as_retriever(
            search_type="similarity_score_threshold",
            search_kwargs={"k": self.k, "score_threshold": self.umbral},
        )
        documentos = recuperador.invoke(pregunta)
        return [
            {"fuente": d.metadata.get("fuente", "desconocida"), "texto": d.page_content}
            for d in documentos
        ]


def construir_prompt(pregunta, fragmentos):
    """Armo los dos mensajes (system y human) numerando cada fragmento para poder citarlo."""
    contexto = "\n\n".join(f"[{i}] {f['texto']}" for i, f in enumerate(fragmentos, start=1))
    return PROMPT_RAG.invoke({"contexto": contexto, "pregunta": pregunta})


class ModeloSimulado:
    """Hace de modelo sin red ni clave: cita la primera linea del contexto, o todas si la
    instruccion del sistema pide usar todo el contexto."""

    nombre = "simulado"

    def generar(self, prompt):
        sistema, humano = (m.content for m in prompt.to_messages())
        contexto = humano.partition("<contexto>\n")[2].partition("\n</contexto>")[0]
        lineas = re.findall(r"^\[(\d+)\] (.+)$", contexto, re.MULTILINE)
        if not lineas:
            return SIN_INFORMACION
        if "todo el contexto" in sistema:
            return " ".join(f"{texto} [{numero}]" for numero, texto in lineas)
        numero, texto = lineas[0]
        return f"{texto} [{numero}]"


def texto_de(contenido):
    """Gemini a veces devuelve el contenido como lista de partes; lo dejo siempre como texto."""
    if isinstance(contenido, list):
        return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in contenido)
    return contenido


class ModeloReal:
    """Envuelve al modelo de chat real (Gemini) con la misma interfaz que el simulado."""

    nombre = "real"

    def __init__(self, llm):
        self.llm = llm

    def generar_con_uso(self, prompt):
        """Devuelvo (texto, uso): uso trae los tokens reales que informo la API, o None si no los informo."""
        respuesta = self.llm.invoke(prompt)
        datos = getattr(respuesta, "usage_metadata", None) or {}
        uso = None
        if datos.get("input_tokens") is not None:
            uso = {"entrada": datos["input_tokens"], "salida": datos.get("output_tokens") or 0}
        return texto_de(respuesta.content), uso

    def generar(self, prompt):
        return self.generar_con_uso(prompt)[0]


def empaquetar(texto, fragmentos):
    """Devuelvo (texto, fuentes): las fuentes son los documentos que el texto cito, sin repetir.
    Si no cito ninguno, no hay respuesta fiable y respondo siempre el mismo mensaje fijo."""
    fuentes = []
    for numero in (int(n) for n in re.findall(r"\[(\d+)\]", texto)):
        if 1 <= numero <= len(fragmentos):
            fuente = fragmentos[numero - 1]["fuente"]
            if fuente not in fuentes:
                fuentes.append(fuente)
    if not fuentes:
        return SIN_INFORMACION, []
    return texto.strip(), fuentes


def tokens_de(uso, prompt, texto):
    """Los tokens de una generacion. Con el motor real son los que devolvio la API; con los demas, una estimacion."""
    if uso:
        return {"entrada": uso["entrada"], "salida": uso["salida"], "estimados": False}
    return {
        "entrada": registro.estimar_tokens(prompt.to_string()),
        "salida": registro.estimar_tokens(texto),
        "estimados": True,
    }


def ejecutar(pregunta, buscador=None, modelo=None, medidas=None):
    """La cadena completa. Por omision usa los componentes simulados.
    Si me pasan `medidas`, anoto ahi lo que mide el registro (tiempo de cada etapa, tokens, fragmentos y resultado);
    la respuesta es la misma con o sin ese diccionario."""
    buscador = buscador or BuscadorSimulado()
    modelo = modelo or ModeloSimulado()
    medidas = {} if medidas is None else medidas
    etapas = medidas.setdefault("etapas_ms", {})
    medidas.update(tokens={"entrada": 0, "salida": 0, "estimados": False}, fragmentos=0, resultado="ok")
    with registro.etapa(etapas, "validar"):
        validar_pregunta(pregunta)
    with registro.etapa(etapas, "buscar"):
        fragmentos = buscador.buscar(pregunta)
    exigir(list[Fragmento], fragmentos, "buscar")
    with registro.etapa(etapas, "filtrar"):
        fragmentos, _ = filtrar_fragmentos(fragmentos)
    medidas["fragmentos"] = len(fragmentos)
    if not fragmentos:
        # sin contexto no llamo al modelo: ahorro tokens y evito que invente
        medidas["resultado"] = "sin_informacion"
        return SIN_INFORMACION, []
    with registro.etapa(etapas, "prompt"):
        prompt = construir_prompt(pregunta, fragmentos)
    with registro.etapa(etapas, "generar"):
        if hasattr(modelo, "generar_con_uso"):
            texto, uso = modelo.generar_con_uso(prompt)
        else:
            texto, uso = modelo.generar(prompt), None
    exigir(str, texto, "generar")
    medidas["tokens"] = tokens_de(uso, prompt, texto)
    with registro.etapa(etapas, "comprobar"):
        # defensas de la salida: primero limpio lo que no debe salir y despues compruebo sobre lo que saldria
        texto = limpiar_salida(texto, internos=[SISTEMA_RAG])
        problemas = problemas_de_respaldo(texto, fragmentos, SIN_INFORMACION, pregunta)
    if problemas:
        # registro solo los codigos de las reglas, nunca el texto de la respuesta ni de la pregunta
        logger.warning("respuesta sin respaldo codigos=%s", ",".join(c for c, _ in problemas))
        medidas["resultado"] = "descartada"
        return SIN_INFORMACION, []
    with registro.etapa(etapas, "empaquetar"):
        salida = empaquetar(texto, fragmentos)
    if salida[0] == SIN_INFORMACION:
        medidas["resultado"] = "sin_informacion"
    return salida