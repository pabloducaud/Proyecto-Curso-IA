from datetime import date
from pathlib import Path

# Matriz de riesgos de mi detector de duplicidad de prestaciones en cuentas medicas: RAG de reglas y agente auditor.
# Uso (desde la raiz):  python -m src.matriz_riesgos   (Python estandar, no llama a la API)
# Genera tambien docs/matriz_riesgos.md, para leerla sin ejecutar codigo.

RAIZ = Path(__file__).resolve().parents[1]
# Desde el Bloque 43 la matriz vigente es gobernanza/riesgos.py (docs/matriz_riesgos.md); esta queda como la del Modulo 2
RUTA_DOCUMENTO = RAIZ / "docs" / "matriz_riesgos_modulo2.md"


def puntaje_riesgo(probabilidad, impacto):
    return probabilidad * impacto


def categoria_riesgo(puntaje):
    if puntaje >= 15:
        return "CRITICO"
    if puntaje >= 9:
        return "ALTO"
    if puntaje >= 4:
        return "MEDIO"
    return "BAJO"


def esta_en_el_limite(probabilidad, impacto):
    """True si un punto mas o menos en probabilidad o impacto le cambia la categoria."""
    categoria_actual = categoria_riesgo(puntaje_riesgo(probabilidad, impacto))
    vecinos = [(probabilidad + 1, impacto), (probabilidad - 1, impacto),
               (probabilidad, impacto + 1), (probabilidad, impacto - 1)]
    for p2, i2 in vecinos:
        if not (1 <= p2 <= 5 and 1 <= i2 <= 5):
            continue
        if categoria_riesgo(puntaje_riesgo(p2, i2)) != categoria_actual:
            return True
    return False


mis_riesgos = [
    {"riesgo": "Anular una prestacion que no estaba duplicada (falso positivo) y perder ese ingreso",
     "probabilidad": 3, "impacto": 5,
     "evidencia": "En resultados/resultados_metricas.json el modelo marco como duplicados 2 casos que no lo eran (casos 9 y 15)",
     "mitigacion": "La anulacion es una herramienta de riesgo alto que exige aprobacion y deja registro (Bloque 23)",
     "supervision": "esperar_aprobacion() antes de anular_prestacion_duplicada en src/agente_con_memoria.py; sin respuesta en 60 s se rechaza"},
    {"riesgo": "Datos de pacientes de una cuenta medica expuestos en logs o trazas",
     "probabilidad": 3, "impacto": 5,
     "evidencia": "resultados/trazas_agente.jsonl (Bloque 23) guardaba la entrada y la respuesta completas; en el cierre del Gate 2 lo corregi y ahora guarda solo largo y huella",
     "mitigacion": "logging_rag.py y agente_con_memoria.py registran solo longitudes, huellas, ids y fuentes, verificado por prueba (Bloque 31 y Gate 2)",
     "supervision": "Solo el equipo de auditoria lee los logs; guardar contenido completo para un incidente requiere aprobacion de la jefatura"},
    {"riesgo": "Nivel de riesgo de devolucion mal calibrado (sesgo hacia 'alto') que desordena la priorizacion",
     "probabilidad": 4, "impacto": 3,
     "evidencia": "7 de 20 respuestas con riesgo distinto al de la referencia, las 7 dicen 'alto' (Bloque 30)",
     "mitigacion": "Metrica F1 y revision manual con rubrica (Bloque 17); dataset PEFT validado y decision documentada (Bloques 29 y 30)",
     "supervision": "El auditor ve el motivo antes de aprobar cada anulacion (Bloque 23) y revisa una muestra de 10 casos con la rubrica del Bloque 17"},
    {"riesgo": "Activar un cambio de prompt sin revision que empeore las respuestas",
     "probabilidad": 3, "impacto": 4,
     "evidencia": "El prompt ya cambio una vez (Bloque 26 a Bloque 31); cada consulta registra version_prompt en resultados/rag_logs.jsonl",
     "mitigacion": "Registro de versiones con huella, modelo y diff (Bloque 32)",
     "supervision": "interrupt() en src/grafo_supervision.py: la version nueva no se activa sin Command(resume=True)"},
    {"riesgo": "Inyeccion de prompt via un documento indexado (por ejemplo, un reclamo de aseguradora)",
     "probabilidad": 2, "impacto": 4,
     "evidencia": "Hoy el corpus lo escribe el equipo de auditoria; el ensayo con un ticket inyectado fue descartado (resultados/rag_logs_demo.jsonl)",
     "mitigacion": "Roles separados, contexto delimitado y filtro de patrones antes del prompt (Bloque 31)",
     "supervision": ""},
    {"riesgo": "La respuesta usa una regla desactualizada porque el indice no se actualizo",
     "probabilidad": 2, "impacto": 3,
     "evidencia": "Las reglas de duplicidad dependen de criterios que el negocio puede ajustar",
     "mitigacion": "Indexacion incremental con ids explicitos: solo recalcula lo que cambio (Bloque 25)",
     "supervision": ""},
    {"riesgo": "La cuota diaria de la API se agota y el servicio deja de responder",
     "probabilidad": 4, "impacto": 2,
     "evidencia": "Error 429 por el limite de 20 solicitudes por dia por modelo durante el desarrollo",
     "mitigacion": "Reintentos con backoff exponencial y jitter (Bloque 13) y mensaje de error corto en vez de traceback",
     "supervision": ""},
    {"riesgo": "La respuesta inventa un dato o cita una fuente que no estaba en el contexto",
     "probabilidad": 2, "impacto": 4,
     "evidencia": "Recall@3 de 0.962 en 14 casos (Bloque 27); la pregunta fuera del corpus respondio 'sin informacion'",
     "mitigacion": "Instruccion de no inventar y deteccion de citas invalidas en cada respuesta (Bloques 26 y 31)",
     "supervision": ""},
]


def evaluar(riesgos):
    for r in riesgos:
        r["puntaje"] = puntaje_riesgo(r["probabilidad"], r["impacto"])
        r["categoria"] = categoria_riesgo(r["puntaje"])
        r["al_limite"] = esta_en_el_limite(r["probabilidad"], r["impacto"])
    return sorted(riesgos, key=lambda x: -x["puntaje"])


def verificar_matriz(riesgos):
    """Reglas de la actividad: al menos 5 filas, valores de 1 a 5, y todo ALTO o CRITICO con supervision."""
    problemas = []
    if len(riesgos) < 5:
        problemas.append(f"hay {len(riesgos)} riesgos y se piden al menos 5")
    for r in riesgos:
        for campo in ("probabilidad", "impacto"):
            if not isinstance(r[campo], int) or not 1 <= r[campo] <= 5:
                problemas.append(f"{r['riesgo'][:40]}: {campo} debe ser un entero de 1 a 5")
        if categoria_riesgo(puntaje_riesgo(r["probabilidad"], r["impacto"])) in ("ALTO", "CRITICO") \
                and not r.get("supervision"):
            problemas.append(f"{r['riesgo'][:40]}: es ALTO o CRITICO y no tiene punto de supervision")
    con_bloque = [r for r in riesgos if "Bloque" in r["mitigacion"]]
    if len(con_bloque) < 2:
        problemas.append("menos de 2 mitigaciones apuntan a algo ya construido (con numero de bloque)")
    return problemas


def generar_documento(riesgos):
    lineas = [
        "# Matriz de riesgos: detector de duplicidad de prestaciones", "",
        f"Generada con `python -m src.matriz_riesgos` el {date.today().strftime('%d-%m-%Y')}. "
        "Puntaje = probabilidad x impacto (1 a 5 cada uno). Cortes: CRITICO desde 15, ALTO desde 9, "
        "MEDIO desde 4. \"Al límite\" = un punto de diferencia le cambia la categoría: conviene que otra "
        "persona revise esa estimación.", "",
        "| Categoría | Puntaje | Riesgo | P | I | Al límite | Mitigación | Punto de supervisión |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in riesgos:
        lineas.append(
            f"| {r['categoria']} | {r['puntaje']} | {r['riesgo']} | {r['probabilidad']} | {r['impacto']} | "
            f"{'sí' if r['al_limite'] else 'no'} | {r['mitigacion']} | {r['supervision'] or 'no requiere (MEDIO)'} |"
        )
    lineas += ["", "## Evidencia de cada estimación", ""]
    lineas += [f"- **{r['riesgo']}:** {r['evidencia']}." for r in riesgos]
    return "\n".join(lineas) + "\n"


if __name__ == "__main__":
    ordenados = evaluar(mis_riesgos)
    for r in ordenados:
        marca = "[AL LIMITE]" if r["al_limite"] else ""
        print(f"{r['categoria']:8} ({r['puntaje']:2}) - {r['riesgo']} {marca}")

    print()
    for r in ordenados:
        if r["al_limite"]:
            print("revisar con otra persona:", r["riesgo"])

    problemas = verificar_matriz(mis_riesgos)
    print(f"\nVerificacion de la matriz: {len(problemas)} problemas")
    for p in problemas:
        print(" -", p)

    RUTA_DOCUMENTO.write_text(generar_documento(ordenados), encoding="utf-8")
    print("Documento generado en docs/" + RUTA_DOCUMENTO.name)
