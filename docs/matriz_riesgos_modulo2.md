# Matriz de riesgos: detector de duplicidad de prestaciones

Generada con `python -m src.matriz_riesgos` el 29-11-2026. Puntaje = probabilidad x impacto (1 a 5 cada uno). Cortes: CRITICO desde 15, ALTO desde 9, MEDIO desde 4. "Al límite" = un punto de diferencia le cambia la categoría: conviene que otra persona revise esa estimación.

| Categoría | Puntaje | Riesgo | P | I | Al límite | Mitigación | Punto de supervisión |
|---|---|---|---|---|---|---|---|
| CRITICO | 15 | Anular una prestacion que no estaba duplicada (falso positivo) y perder ese ingreso | 3 | 5 | sí | La anulacion es una herramienta de riesgo alto que exige aprobacion y deja registro (Bloque 23) | esperar_aprobacion() antes de anular_prestacion_duplicada en src/agente_con_memoria.py; sin respuesta en 60 s se rechaza |
| CRITICO | 15 | Datos de pacientes de una cuenta medica expuestos en logs o trazas | 3 | 5 | sí | logging_rag.py y agente_con_memoria.py registran solo longitudes, huellas, ids y fuentes, verificado por prueba (Bloque 31 y Gate 2) | Solo el equipo de auditoria lee los logs; guardar contenido completo para un incidente requiere aprobacion de la jefatura |
| ALTO | 12 | Nivel de riesgo de devolucion mal calibrado (sesgo hacia 'alto') que desordena la priorizacion | 4 | 3 | sí | Metrica F1 y revision manual con rubrica (Bloque 17); dataset PEFT validado y decision documentada (Bloques 29 y 30) | El auditor ve el motivo antes de aprobar cada anulacion (Bloque 23) y revisa una muestra de 10 casos con la rubrica del Bloque 17 |
| ALTO | 12 | Activar un cambio de prompt sin revision que empeore las respuestas | 3 | 4 | sí | Registro de versiones con huella, modelo y diff (Bloque 32) | interrupt() en src/grafo_supervision.py: la version nueva no se activa sin Command(resume=True) |
| MEDIO | 8 | Inyeccion de prompt via un documento indexado (por ejemplo, un reclamo de aseguradora) | 2 | 4 | sí | Roles separados, contexto delimitado y filtro de patrones antes del prompt (Bloque 31) | no requiere (MEDIO) |
| MEDIO | 8 | La cuota diaria de la API se agota y el servicio deja de responder | 4 | 2 | sí | Reintentos con backoff exponencial y jitter (Bloque 13) y mensaje de error corto en vez de traceback | no requiere (MEDIO) |
| MEDIO | 8 | La respuesta inventa un dato o cita una fuente que no estaba en el contexto | 2 | 4 | sí | Instruccion de no inventar y deteccion de citas invalidas en cada respuesta (Bloques 26 y 31) | no requiere (MEDIO) |
| MEDIO | 6 | La respuesta usa una regla desactualizada porque el indice no se actualizo | 2 | 3 | sí | Indexacion incremental con ids explicitos: solo recalcula lo que cambio (Bloque 25) | no requiere (MEDIO) |

## Evidencia de cada estimación

- **Anular una prestacion que no estaba duplicada (falso positivo) y perder ese ingreso:** En resultados/resultados_metricas.json el modelo marco como duplicados 2 casos que no lo eran (casos 9 y 15).
- **Datos de pacientes de una cuenta medica expuestos en logs o trazas:** resultados/trazas_agente.jsonl (Bloque 23) guardaba la entrada y la respuesta completas; en el cierre del Gate 2 lo corregi y ahora guarda solo largo y huella.
- **Nivel de riesgo de devolucion mal calibrado (sesgo hacia 'alto') que desordena la priorizacion:** 7 de 20 respuestas con riesgo distinto al de la referencia, las 7 dicen 'alto' (Bloque 30).
- **Activar un cambio de prompt sin revision que empeore las respuestas:** El prompt ya cambio una vez (Bloque 26 a Bloque 31); cada consulta registra version_prompt en resultados/rag_logs.jsonl.
- **Inyeccion de prompt via un documento indexado (por ejemplo, un reclamo de aseguradora):** Hoy el corpus lo escribe el equipo de auditoria; el ensayo con un ticket inyectado fue descartado (resultados/rag_logs_demo.jsonl).
- **La cuota diaria de la API se agota y el servicio deja de responder:** Error 429 por el limite de 20 solicitudes por dia por modelo durante el desarrollo.
- **La respuesta inventa un dato o cita una fuente que no estaba en el contexto:** Recall@3 de 0.962 en 14 casos (Bloque 27); la pregunta fuera del corpus respondio 'sin informacion'.
- **La respuesta usa una regla desactualizada porque el indice no se actualizo:** Las reglas de duplicidad dependen de criterios que el negocio puede ajustar.
