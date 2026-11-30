# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Dataset de tuning de mi detector de duplicidad de prestaciones en cuentas medicas.
import json
from collections import Counter

from google.genai import types

# Dataset de tuning (PEFT) para un problema de comportamiento del detector, no de informacion faltante:
# en mis 20 respuestas de evaluacion, 7 (35 %) tenian un nivel de riesgo distinto al esperado,
# y en las 7 el modelo respondio "alto". El modelo sabe que es un duplicado; lo que falla es
# responder siempre con el mismo formato y calibrar el riesgo.
#
# Tarea: dada una cuenta corta, devolver siempre un JSON con tres campos de valores fijos.
# Datos 100 % ficticios y distintos de los 20 casos de evaluacion (para no mezclar entrenamiento y prueba).
# Uso (desde la raiz):  python -m src.dataset_tuning   (no llama a la API ni genera costo)

CLAVES = ("duplicado", "regla", "riesgo")
VALORES_PERMITIDOS = {
    "regla": {"misma_hora", "nombre_equivalente", "ventana_4h", "dia_cama", "insumo",
              "bilateral", "dosis_distintas", "fechas_distintas", "ninguna"},
    "riesgo": {"alto", "medio", "bajo", "ninguno"},
}

ejemplos_raw = [
    # --- riesgo alto: duplicidad evidente ---
    ("Cuenta: 1) Perfil lipídico 07:30. 2) Perfil lipídico 07:30.",
     {"duplicado": True, "regla": "misma_hora", "riesgo": "alto"}),
    ("Cuenta: 1) Glicemia 06:00. 2) Glicemia 06:00. 3) Creatinina 06:05.",
     {"duplicado": True, "regla": "misma_hora", "riesgo": "alto"}),
    ("Cuenta: 1) Uso de pabellón 09:00. 2) Uso de pabellón 09:00. 3) Colecistectomía 09:15.",
     {"duplicado": True, "regla": "misma_hora", "riesgo": "alto"}),
    ("Cuenta: 1) Día cama sala 05-04. 2) Día cama sala 05-04.",
     {"duplicado": True, "regla": "dia_cama", "riesgo": "alto"}),
    # --- riesgo medio: depende de una interpretacion (nombres equivalentes, ventana de 4 h) ---
    ("Cuenta: 1) ECG 11:00. 2) Electrocardiograma 11:05.",
     {"duplicado": True, "regla": "nombre_equivalente", "riesgo": "medio"}),
    ("Cuenta: 1) Placa de tórax 13:00. 2) Radiografía de tórax 13:10.",
     {"duplicado": True, "regla": "nombre_equivalente", "riesgo": "medio"}),
    ("Cuenta: 1) Sesión de kinesiología 08:00. 2) Sesión de kinesiología 09:30.",
     {"duplicado": True, "regla": "ventana_4h", "riesgo": "medio"}),
    ("Cuenta: 1) Sesión de fonoaudiología 14:00. 2) Sesión de fonoaudiología 17:00.",
     {"duplicado": True, "regla": "ventana_4h", "riesgo": "medio"}),
    # --- riesgo bajo: insumos repetidos de monto pequeno ---
    ("Cuenta: 1) Jeringa 10 ml x1 12:00. 2) Jeringa 10 ml x1 12:00.",
     {"duplicado": True, "regla": "insumo", "riesgo": "bajo"}),
    ("Cuenta: 1) Gasa estéril x4 16:20. 2) Gasa estéril x4 16:20.",
     {"duplicado": True, "regla": "insumo", "riesgo": "bajo"}),
    ("Cuenta: 1) Apósito x2 08:45. 2) Apósito x2 08:45. 3) Curación simple 08:50.",
     {"duplicado": True, "regla": "insumo", "riesgo": "bajo"}),
    # --- sin duplicado: los casos donde el modelo mas se equivoco diciendo "alto" ---
    ("Cuenta: 1) Sesión de kinesiología 08:00. 2) Sesión de kinesiología 12:00.",
     {"duplicado": False, "regla": "ventana_4h", "riesgo": "ninguno"}),
    ("Cuenta: 1) Ecografía de mano derecha 10:00. 2) Ecografía de mano izquierda 10:05.",
     {"duplicado": False, "regla": "bilateral", "riesgo": "ninguno"}),
    ("Cuenta: 1) Ibuprofeno 400 mg 07:00. 2) Ibuprofeno 400 mg 15:00.",
     {"duplicado": False, "regla": "dosis_distintas", "riesgo": "ninguno"}),
    ("Cuenta: 1) Hemograma 03-05. 2) Hemograma 04-05.",
     {"duplicado": False, "regla": "fechas_distintas", "riesgo": "ninguno"}),
    ("Cuenta: 1) Consulta médica 09:00. 2) Hemograma 09:20. 3) Orina completa 09:30.",
     {"duplicado": False, "regla": "ninguna", "riesgo": "ninguno"}),
]


def construir_examples(ejemplos):
    return [
        types.TuningExample(text_input=texto, output=json.dumps(salida, ensure_ascii=False))
        for texto, salida in ejemplos
    ]


def chequear_balance(ejemplos, clave):
    return Counter(salida[clave] for _, salida in ejemplos)


def validar_dataset(examples, claves_esperadas=CLAVES):
    """Revisa cada ejemplo y devuelve TODOS los problemas que encuentre (lista vacia = listo)."""
    problemas = []
    vistos = set()
    for i, ej in enumerate(examples):
        if not ej.text_input or not ej.text_input.strip():
            problemas.append(f"ejemplo {i}: text_input vacio")
        if not ej.output or not ej.output.strip():
            problemas.append(f"ejemplo {i}: output vacio")
            continue
        if ej.text_input in vistos:
            problemas.append(f"ejemplo {i}: text_input duplicado")
        vistos.add(ej.text_input)
        try:
            salida = json.loads(ej.output)
        except json.JSONDecodeError:
            problemas.append(f"ejemplo {i}: output no es JSON valido")
            continue
        for clave in claves_esperadas:
            if clave not in salida:
                problemas.append(f'ejemplo {i}: output no tiene la clave "{clave}"')
        # Lo agrego yo, mas alla de la leccion: valores fuera de la lista fija y etiquetas contradictorias.
        for clave, permitidos in VALORES_PERMITIDOS.items():
            if clave in salida and salida[clave] not in permitidos:
                problemas.append(f'ejemplo {i}: valor no permitido en "{clave}": {salida[clave]}')
        if "duplicado" in salida and "riesgo" in salida:
            if salida["duplicado"] is False and salida["riesgo"] != "ninguno":
                problemas.append(f"ejemplo {i}: etiqueta contradictoria (no es duplicado pero tiene riesgo)")
            if salida["duplicado"] is True and salida["riesgo"] == "ninguno":
                problemas.append(f"ejemplo {i}: etiqueta contradictoria (es duplicado pero riesgo ninguno)")
    return problemas


if __name__ == "__main__":
    examples = construir_examples(ejemplos_raw)
    print(len(examples), "ejemplos construidos")
    print(examples[0])

    print("\nBalance por riesgo (la conducta que quiero corregir):")
    balance = chequear_balance(ejemplos_raw, "riesgo")
    for categoria, cuenta in balance.most_common():
        print(f"  {categoria}: {cuenta}")
    print(f"  razon max/min: {max(balance.values()) / min(balance.values()):.1f}x")

    problemas = validar_dataset(examples)
    print(f"\n{len(examples)} ejemplos, {len(problemas)} problemas encontrados")
    for p in problemas:
        print(" -", p)

    # Compruebo que el validador de verdad detecta errores, rompiendo ejemplos a proposito.
    rotos = examples + [
        types.TuningExample(text_input="", output='{"duplicado": true, "regla": "misma_hora"}'),
        types.TuningExample(text_input=ejemplos_raw[0][0], output="no es json"),
        types.TuningExample(text_input="Cuenta: 1) Test 10:00.",
                            output='{"duplicado": false, "regla": "misma_hora", "riesgo": "alto"}'),
    ]
    problemas_rotos = validar_dataset(rotos)
    print(f"\nPrueba con 3 ejemplos rotos a proposito: {len(problemas_rotos)} problemas encontrados")
    for p in problemas_rotos:
        print(" -", p)

    # El envio real del trabajo de tuning (client.tunings.tune) no se ejecuta: depende de que mi cuenta
    # tenga el tuning habilitado y puede generar costo. La configuracion que usaria es:
    config = types.CreateTuningJobConfig(
        tuning_mode=types.TuningMode.TUNING_MODE_PEFT_ADAPTER,
        adapter_size=types.AdapterSize.ADAPTER_SIZE_FOUR, #adapter chico para un dataset chico (evita memorizar)
        epoch_count=5,
        tuned_model_display_name="detector-duplicidad-riesgo",
    )
    print("\nConfiguracion PEFT preparada (no enviada):", config.tuning_mode, config.adapter_size, "epocas:", config.epoch_count)
