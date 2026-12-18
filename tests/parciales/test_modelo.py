# Pruebas parciales de generar (el modelo). El simulado se prueba con prompts escritos a mano;
# el real, con un modelo de chat falso que no usa red ni clave.
from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate

from servicio.cadena import ModeloReal, ModeloSimulado
from servicio.prompts import SIN_INFORMACION

PLANTILLA = ChatPromptTemplate.from_messages(
    [("system", "{sistema}"), ("human", "<contexto>\n{contexto}\n</contexto>\n\nPregunta: {pregunta}")]
)
CONTEXTO = "[1] Una dosis en otro horario no es duplicado.\n\n[2] El riesgo es alto si es evidente."


def prompt(sistema="Responde.", contexto=CONTEXTO):
    return PLANTILLA.invoke({"sistema": sistema, "contexto": contexto, "pregunta": "¿Qué?"})


class ModeloDeChatFalso:
    """Hace de Gemini: devuelve el contenido que se le indica, sin red ni clave."""

    def __init__(self, contenido):
        self.contenido = contenido

    def invoke(self, prompt):
        return AIMessage(content=self.contenido)


def test_responde_con_la_primera_linea_del_contexto_y_su_numero():
    assert ModeloSimulado().generar(prompt()) == "Una dosis en otro horario no es duplicado. [1]"


def test_sin_contexto_dice_que_no_sabe():
    assert ModeloSimulado().generar(prompt(contexto="")) == SIN_INFORMACION


def test_si_el_sistema_pide_todo_el_contexto_junta_todas_las_lineas():
    texto = ModeloSimulado().generar(prompt(sistema="Usa todo el contexto."))
    assert texto == "Una dosis en otro horario no es duplicado. [1] El riesgo es alto si es evidente. [2]"


def test_el_modelo_real_devuelve_el_texto_del_mensaje():
    assert ModeloReal(ModeloDeChatFalso("Respuesta [1]")).generar(prompt()) == "Respuesta [1]"


def test_el_modelo_real_junta_el_contenido_cuando_llega_en_partes():
    partes = [{"type": "text", "text": "Hola "}, {"type": "text", "text": "mundo [1]"}]
    assert ModeloReal(ModeloDeChatFalso(partes)).generar(prompt()) == "Hola mundo [1]"


def test_contrato_generar_siempre_devuelve_un_texto():
    modelos = [
        ModeloSimulado(),
        ModeloReal(ModeloDeChatFalso("Texto")),
        ModeloReal(ModeloDeChatFalso([{"type": "text", "text": "Texto"}])),
    ]
    for modelo in modelos:
        for contexto in (CONTEXTO, ""):
            assert isinstance(modelo.generar(prompt(contexto=contexto)), str)
