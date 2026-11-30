# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Pruebas de personalizacion de mi detector de duplicidad en cuentas medicas.
from google.genai import types

from src import dataset_tuning as ds
from src import decision as dec


# ================= DATASET DE TUNING =================
def test_dataset_tiene_al_menos_10_ejemplos_y_pasa_la_validacion():
    examples = ds.construir_examples(ds.ejemplos_raw)
    assert len(examples) >= 10
    assert ds.validar_dataset(examples) == []


def test_dataset_cubre_los_cuatro_niveles_de_riesgo_sin_desbalance_extremo():
    balance = ds.chequear_balance(ds.ejemplos_raw, "riesgo")
    assert set(balance) == {"alto", "medio", "bajo", "ninguno"}
    assert max(balance.values()) / min(balance.values()) <= 2


def test_validador_detecta_json_invalido_clave_faltante_y_duplicado():
    examples = ds.construir_examples(ds.ejemplos_raw[:1]) + [
        types.TuningExample(text_input=ds.ejemplos_raw[0][0], output="no es json"),
        types.TuningExample(text_input="otra", output='{"duplicado": true, "regla": "insumo"}'),
    ]
    problemas = ds.validar_dataset(examples)
    assert any("duplicado" in p and "text_input" in p for p in problemas)
    assert any("no es JSON valido" in p for p in problemas)
    assert any('clave "riesgo"' in p for p in problemas)


def test_validador_detecta_etiquetas_contradictorias_y_valores_no_permitidos():
    examples = [
        types.TuningExample(text_input="a", output='{"duplicado": false, "regla": "insumo", "riesgo": "alto"}'),
        types.TuningExample(text_input="b", output='{"duplicado": true, "regla": "inventada", "riesgo": "ninguno"}'),
    ]
    problemas = ds.validar_dataset(examples)
    assert sum("contradictoria" in p for p in problemas) == 2
    assert any("valor no permitido" in p for p in problemas)


# ================= METODO DE DECISION =================
def test_metodo_reporta_empates_en_vez_de_esconderlos():
    respuestas = {
        "informacion_cambia_seguido": False, "problema_de_formato_o_tono": True,
        "dataset_grande_y_de_calidad": True, "presupuesto_limitado_o_iterar_rapido": False,
        "necesita_multiples_variantes": False,
    }
    puntos, ganadoras = dec.recomendar_estrategia(respuestas)
    assert puntos == {"RAG": 0, "Fine-tuning completo": 3, "PEFT": 3}
    assert ganadoras == ["Fine-tuning completo", "PEFT"]


def test_mi_caso_da_peft_y_el_documento_lo_refleja():
    puntos, ganadoras = dec.recomendar_estrategia(dec.respuestas_mi_caso)
    assert ganadoras == ["PEFT"]
    documento = dec.RUTA_DOCUMENTO.read_text(encoding="utf-8")
    assert f"PEFT: {puntos['PEFT']} puntos" in documento
    assert "[COMPLETAR" not in documento


def test_sensibilidad_identifica_las_respuestas_que_cambian_el_resultado():
    filas = dec.analisis_sensibilidad(dec.respuestas_mi_caso)
    cambian = {clave for clave, _, _, cambio in filas if cambio == "CAMBIA"}
    assert cambian == {"informacion_cambia_seguido", "problema_de_formato_o_tono"}
