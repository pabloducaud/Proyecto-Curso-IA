# Pruebas parciales de construir_prompt. Los fragmentos se escriben a mano en cada prueba.
from servicio.cadena import construir_prompt

UNO = {"fuente": "medicamentos_dosis.md", "texto": "Una dosis en otro horario no es duplicado."}
DOS = {"fuente": "niveles_riesgo.md", "texto": "El riesgo es alto si la duplicidad es evidente."}


def test_el_prompt_incluye_la_pregunta_y_el_contexto_numerado():
    mensajes = construir_prompt("¿Es duplicado?", [UNO]).to_messages()
    humano = mensajes[1].content
    assert "Pregunta: ¿Es duplicado?" in humano
    assert "[1] Una dosis en otro horario no es duplicado." in humano


def test_varios_fragmentos_van_numerados_y_en_su_orden():
    humano = construir_prompt("¿Y el riesgo?", [UNO, DOS]).to_messages()[1].content
    assert humano.index("[1] Una dosis") < humano.index("[2] El riesgo")


def test_el_contexto_va_delimitado_como_dato():
    humano = construir_prompt("¿Es duplicado?", [UNO]).to_messages()[1].content
    assert "<contexto>\n[1] Una dosis en otro horario no es duplicado.\n</contexto>" in humano


def test_el_sistema_no_recibe_ni_la_pregunta_ni_el_contexto():
    sistema = construir_prompt("PREGUNTA-UNICA", [UNO]).to_messages()[0].content
    assert "PREGUNTA-UNICA" not in sistema
    assert "Una dosis en otro horario" not in sistema


def test_el_sistema_pide_usar_todo_el_contexto():
    sistema = construir_prompt("¿Y el riesgo?", [UNO, DOS]).to_messages()[0].content
    assert "todo el contexto" in sistema


def test_contrato_dos_mensajes_con_roles_system_y_human():
    for fragmentos in ([], [UNO], [UNO, DOS]):
        mensajes = construir_prompt("¿Qué pasa?", fragmentos).to_messages()
        assert [m.type for m in mensajes] == ["system", "human"]
        assert all(isinstance(m.content, str) for m in mensajes)
