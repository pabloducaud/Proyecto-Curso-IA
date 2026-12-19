from pathlib import Path

# Decido como personalizar mi detector de duplicidad de prestaciones en cuentas medicas: RAG, PEFT o fine-tuning.
# Uso (desde la raiz):  python -m src.decision   (Python estandar, no llama a la API)

RAIZ = Path(__file__).resolve().parents[1]
RUTA_DOCUMENTO = RAIZ / "docs" / "decision_personalizacion.md"


def recomendar_estrategia(respuestas):
    puntos = {"RAG": 0, "Fine-tuning completo": 0, "PEFT": 0}

    if respuestas["informacion_cambia_seguido"]:
        puntos["RAG"] += 3
    if respuestas["problema_de_formato_o_tono"]:
        puntos["PEFT"] += 2
        puntos["Fine-tuning completo"] += 1
    if respuestas["dataset_grande_y_de_calidad"]:
        puntos["Fine-tuning completo"] += 2
        puntos["PEFT"] += 1
    if respuestas["presupuesto_limitado_o_iterar_rapido"]:
        puntos["RAG"] += 2
        puntos["PEFT"] += 1
    if respuestas["necesita_multiples_variantes"]:
        puntos["PEFT"] += 2

    maximo = max(puntos.values())
    # Guardo todas las tecnicas con el puntaje maximo: asi un empate queda visible.
    ganadoras = [tecnica for tecnica, p in puntos.items() if p == maximo]
    return puntos, ganadoras


# Mis respuestas, cada una con la evidencia de mi proyecto que la sustenta.
respuestas_mi_caso = {
    # El corpus de reglas (corpus/*.md) se creo el 29-11-2026 y no tiene historial de cambios:
    # no puedo mostrar 1 cambio al mes. Es la respuesta en la que mas dudo (ver sensibilidad).
    "informacion_cambia_seguido": False,
    # En resultados/resultados_metricas.json, 7 de 20 respuestas (35 %) tienen un riesgo distinto al de la
    # referencia, y las 7 dicen "alto". El umbral del curso es 3 de 20.
    "problema_de_formato_o_tono": True,
    # src/dataset_tuning.py tiene 16 ejemplos etiquetados: menos de los 200 del criterio.
    "dataset_grande_y_de_calidad": False,
    # Uso la API gratuita: 20 solicitudes por dia por modelo, y no puedo pagar entrenamientos.
    "presupuesto_limitado_o_iterar_rapido": True,
    # Un solo detector de duplicidad para todo el sistema.
    "necesita_multiples_variantes": False,
}


def analisis_sensibilidad(respuestas):
    """Cambia una respuesta a la vez y muestra si cambia la recomendacion."""
    _, base = recomendar_estrategia(respuestas)
    filas = []
    for clave in respuestas:
        variante = dict(respuestas)
        variante[clave] = not variante[clave]
        _, ganadoras_v = recomendar_estrategia(variante)
        cambio = "CAMBIA" if set(ganadoras_v) != set(base) else "igual"
        filas.append((clave, variante[clave], ganadoras_v, cambio))
    return filas


def generar_esqueleto_decision(problema, puntos, ganadoras):
    empate = len(ganadoras) > 1
    lineas = ["# Decision de personalizacion", "", "## 1. El problema", problema, "",
              "## 2. Resultado del metodo de decision"]
    for tecnica, p in sorted(puntos.items(), key=lambda x: -x[1]):
        lineas.append(f"- {tecnica}: {p} puntos")
    if empate:
        lineas += ["", f"**Empate entre: {', '.join(ganadoras)}**"]
    lineas += ["", "## 3. Tecnica elegida y por que"]
    if empate:
        lineas.append("[COMPLETAR: el puntaje no resolvio el empate solo -- justifica aqui con criterio propio]")
    else:
        lineas.append(f"[COMPLETAR: por que {ganadoras[0]} responde mejor a este caso]")
    lineas += ["", "## 4. Que necesitarias para ejecutarla",
               "[COMPLETAR: corpus faltante, o cantidad de ejemplos etiquetados que faltan]"]
    return "\n".join(lineas)


if __name__ == "__main__":
    if any(valor is None for valor in respuestas_mi_caso.values()):
        raise SystemExit("Completa las cinco respuestas con True o False antes de continuar.")

    puntos, ganadoras = recomendar_estrategia(respuestas_mi_caso)
    print(puntos)
    print("candidatas:", ganadoras)

    print("\nAnalisis de sensibilidad (cambio una respuesta a la vez):")
    for clave, valor, ganadoras_v, cambio in analisis_sensibilidad(respuestas_mi_caso):
        print(f"  {clave} -> {valor}: {ganadoras_v}  [{cambio}]")

    # Genero el esqueleto solo si el documento no existe, para no pisar lo que ya complete a mano.
    if RUTA_DOCUMENTO.exists():
        print(f"\n{RUTA_DOCUMENTO.name} ya existe: no se sobrescribe.")
    else:
        esqueleto = generar_esqueleto_decision(
            "El detector de duplicidad no calibra bien el nivel de riesgo de devolución.",
            puntos, ganadoras,
        )
        RUTA_DOCUMENTO.write_text(esqueleto, encoding="utf-8")
        print(f"\nEsqueleto creado en docs/{RUTA_DOCUMENTO.name}")
