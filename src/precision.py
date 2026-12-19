# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Evaluo la precision de mi detector de duplicidad de prestaciones con 20 cuentas medicas ficticias.
from collections import Counter
from .pipeline_limpieza import procesar_texto
from .cliente import consultar_modelo
import json
from pathlib import Path


def contar_coincidencias(
    tokens_referencia: list[str],
    tokens_respuesta: list[str],
) -> int:
    """Cuenta las coincidencias entre referencia y respuesta."""
    conteo_referencia = Counter(tokens_referencia)
    conteo_respuesta = Counter(tokens_respuesta)
    interseccion = conteo_referencia & conteo_respuesta
    return sum(interseccion.values())


def calcular_precision_cobertura_f1(
    tokens_referencia: list[str],
    tokens_respuesta: list[str],
) -> dict[str, float]:
    """Calcula precisión, cobertura y F1 de dos listas de tokens."""
    coincidencias = contar_coincidencias(
        tokens_referencia, tokens_respuesta
    )

    if not tokens_respuesta or not tokens_referencia:
        return {"precision": 0.0, "cobertura": 0.0, "f1": 0.0}

    precision = coincidencias / len(tokens_respuesta)
    cobertura = coincidencias / len(tokens_referencia)

    if precision + cobertura == 0:
        f1 = 0.0
    else:
        f1 = 2 * precision * cobertura / (precision + cobertura)

    resultado = {
        "precision": precision,
        "cobertura": cobertura,
        "f1": f1,
    }

    return resultado


def calcular_metricas(texto_referencia, texto_respuesta):
    tokens_referencia = procesar_texto(texto_referencia)
    tokens_respuesta = procesar_texto(texto_respuesta)

    return calcular_precision_cobertura_f1(
        tokens_referencia, tokens_respuesta
    )


def resumir_metricas(resultados):
    if not resultados:
        return {
            "precision_promedio": 0,
            "cobertura_promedio": 0,
            "f1_promedio": 0,
        }
    n = len(resultados)
    return {
        "precision_promedio": sum(
            r["precision"] for r in resultados
        ) / n,
        "cobertura_promedio": sum(
            r["cobertura"] for r in resultados
        ) / n,
        "f1_promedio": sum(r["f1"] for r in resultados) / n,
    }


# Casos ficticios de duplicidad: (cuenta medica, referencia que yo esperaria).
# Entre parentesis dejo que debilidad de la metrica quiero revisar con cada caso.
casos = [
    (   # 1 - sinonimo
        "Cuenta A: 1) Radiografía de tórax 08:10. 2) Rx tórax 08:15. 3) Hemograma 09:00.",
        "Radiografía de tórax y Rx tórax están duplicadas, riesgo alto.",
    ),
    (   # 2 - caso simple
        "Cuenta B: 1) Hemograma 10:00. 2) Hemograma 10:00. 3) Perfil bioquímico 10:05.",
        "Hemograma está duplicado el mismo día a la misma hora, riesgo alto.",
    ),
    (   # 3 - cuenta limpia
        "Cuenta C: 1) Hemograma 09:00. 2) Perfil lipídico 09:05. 3) Glicemia 09:10.",
        "No hay prestaciones duplicadas.",
    ),
    (   # 4 - mismo dia, hora distinta
        "Cuenta D: 1) Ecografía abdominal 09:00. 2) Ecografía abdominal 15:00.",
        "Ecografía abdominal se cobró dos veces el mismo día con horas distintas, riesgo medio.",
    ),
    (   # 5 - insumo repetido
        "Cuenta E: 1) Guantes estériles x2. 2) Guantes estériles x2. 3) Sutura simple.",
        "Guantes estériles aparecen repetidos en dos líneas, riesgo bajo.",
    ),
    (   # 6 - bilateral no duplica
        "Cuenta F: 1) Artroscopía de rodilla derecha 11:00. 2) Artroscopía de rodilla izquierda 11:00.",
        "No hay duplicado porque la cirugía es bilateral y se justifica el cobro de ambos lados.",
    ),
    (   # 7 - caso simple
        "Cuenta G: 1) Colgajo simple 20:15. 2) Colgajo simple 20:15.",
        "Colgajo simple está duplicado a la misma hora, riesgo alto.",
    ),
    (   # 8 - dato numerico (ventana de 4 horas)
        "Cuenta H: 1) Sesión de kinesiología 10:00. 2) Sesión de kinesiología 12:00.",
        "Sesión de kinesiología está duplicada, ocurre dentro de 4 horas, riesgo medio.",
    ),
    (   # 9 - negacion y numero
        "Cuenta I: 1) Sesión de kinesiología 10:00. 2) Sesión de kinesiología 15:00.",
        "No hay duplicado porque las sesiones están separadas por más de 4 horas.",
    ),
    (   # 10 - caso simple
        "Cuenta J: 1) Día cama 12-03 UCI. 2) Día cama 12-03 UCI.",
        "Día cama está duplicado el mismo día, riesgo alto.",
    ),
    (   # 11 - sinonimo
        "Cuenta K: 1) Tomografía computada de encéfalo 14:00. 2) TAC de cerebro 14:10.",
        "Tomografía de encéfalo y TAC de cerebro son el mismo examen duplicado, riesgo alto.",
    ),
    (   # 12 - sinonimo
        "Cuenta L: 1) Consulta médica 09:30. 2) Atención médica ambulatoria 09:30.",
        "Consulta médica y atención médica ambulatoria son la misma prestación duplicada, riesgo medio.",
    ),
    (   # 13 - negacion
        "Cuenta M: 1) Paracetamol 1 g 08:00. 2) Paracetamol 1 g 14:00.",
        "No hay duplicado porque son dosis distintas en horarios distintos.",
    ),
    (   # 14 - caso simple
        "Cuenta N: 1) Electrocardiograma 16:00. 2) Electrocardiograma 16:00. 3) Troponina 16:05.",
        "Electrocardiograma está duplicado a la misma hora, riesgo alto.",
    ),
    (   # 15 - negacion y fecha
        "Cuenta O: 1) Radiografía de columna 12-03. 2) Radiografía de columna 13-03.",
        "No hay duplicado porque los exámenes son de fechas distintas.",
    ),
    (   # 16 - caso simple
        "Cuenta P: 1) Anestesia general 08:00. 2) Anestesia general 08:00. 3) Apendicectomía 08:10.",
        "Anestesia general está duplicada en la misma cirugía, riesgo alto.",
    ),
    (   # 17 - caso simple
        "Cuenta Q: 1) Uso de pabellón 07:00. 2) Uso de pabellón 07:00.",
        "Uso de pabellón está duplicado en el mismo horario, riesgo alto.",
    ),
    (   # 18 - bilateral no duplica
        "Cuenta R: 1) Radiografía de rodilla derecha 10:00. 2) Radiografía de rodilla izquierda 10:05.",
        "No hay duplicado porque cada radiografía corresponde a una rodilla distinta.",
    ),
    (   # 19 - dato numerico (tres lineas iguales)
        "Cuenta S: 1) Oxígeno suplementario 08:00. 2) Oxígeno suplementario 08:00. 3) Oxígeno suplementario 08:00.",
        "Oxígeno suplementario aparece en tres líneas iguales, riesgo medio.",
    ),
    (   # 20 - cuenta limpia
        "Cuenta T: 1) Consulta cardiológica 10:00. 2) Ecocardiograma 10:30. 3) Electrocardiograma 11:00. 4) Hemograma 11:15.",
        "No hay prestaciones duplicadas.",
    ),
]

SYSTEM_INSTRUCTION = (
    "Eres un auditor de cuentas médicas. Responde en español, en una sola "
    "oración de máximo 20 palabras: indica qué prestaciones están duplicadas "
    "y el riesgo de devolución (alto, medio o bajo), o que no hay duplicados. "
    "Sin listas, ejemplos ni introducciones."
)


def main():
    raiz = Path(__file__).resolve().parents[1]
    ruta_resultados = raiz / "resultados/resultados_metricas.json"

    # Recupero las respuestas guardadas en una ejecucion anterior.
    if ruta_resultados.exists():
        with ruta_resultados.open(
            "r",
            encoding="utf-8"
        ) as archivo:
            resultados = json.load(archivo)
    else:
        resultados = []

    # Identifico los casos ya completados.
    completados = {
        (caso["consulta"], caso["referencia"])
        for caso in resultados
    }

    for numero, (consulta, referencia) in enumerate(
        casos,
        start=1
    ):
        # Continuo sin repetir las consultas ya guardadas.
        if (consulta, referencia) in completados:
            print("Ya guardada:", consulta)
            continue

        try:
            respuesta = consultar_modelo(
                consulta,
                system_instruction=SYSTEM_INSTRUCTION
            )

        except (RuntimeError, ValueError) as error:
            print("\nSe detuvo la generación:", error)
            print(f"Respuestas guardadas: {len(resultados)}")
            break

        metricas = calcular_metricas(referencia, respuesta)

        resultados.append({
            "id": numero,
            "consulta": consulta,
            "referencia": referencia,
            "respuesta": respuesta,
            **metricas,
        })

        # Guardo inmediatamente despues de cada respuesta.
        with ruta_resultados.open(
            "w",
            encoding="utf-8"
        ) as archivo:
            json.dump(
                resultados,
                archivo,
                indent=2,
                ensure_ascii=False
            )

        completados.add((consulta, referencia))

        print("\nConsulta:", consulta)
        print("Respuesta:", respuesta)
        print("Métricas:", metricas)
        print(f"Guardadas: {len(resultados)}/{len(casos)}")

    print("Promedios")
    print(resumir_metricas(resultados))

    peores_casos = sorted(resultados, key=lambda r: r["f1"])

    for caso in peores_casos[:3]:
        print(caso["consulta"], caso["f1"])


if __name__ == "__main__":
    main()
