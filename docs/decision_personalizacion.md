# Decisión de personalización: detector de duplicidad de prestaciones

## 1. El problema

El detector no calibra bien el nivel de riesgo de devolución. En las 20 respuestas de `resultados/resultados_metricas.json` (Bloque 17), 7 (35 %) tienen un riesgo distinto al de la referencia, y las 7 dicen "alto": tres casos de riesgo medio (4, 8 y 12), uno de riesgo bajo (5), uno de riesgo medio con tres líneas iguales (19) y dos casos sin duplicado (9 y 15). El modelo sí reconoce qué es una duplicidad; lo que falla es la consistencia del juicio, siempre inclinado hacia "alto".

El formato de salida no es el problema: `src/main.py` ya obliga a responder en JSON con `response_schema`, sin entrenar nada.

## 2. Resultado del método de decisión

Calculado con `src/decision.py`:

- PEFT: 3 puntos
- RAG: 2 puntos
- Fine-tuning completo: 1 punto

No hay empate. Respuestas y su evidencia:

| Pregunta | Respuesta | Evidencia |
|---|---|---|
| ¿La información cambia seguido? | No | El corpus de reglas (`corpus/*.md`) se creó el 29-11-2026 y no tiene historial: no puedo mostrar un cambio al mes. |
| ¿Hay un problema de formato o tono? | Sí | 7 de 20 respuestas con el riesgo equivocado (el umbral del curso es 3 de 20). |
| ¿Hay un dataset grande y de calidad? | No | `src/dataset_tuning.py` tiene 16 ejemplos, menos de los 200 del criterio. |
| ¿Presupuesto limitado o hay que iterar rápido? | Sí | API gratuita: 20 solicitudes por día por modelo y sin presupuesto para entrenar. |
| ¿Se necesitan varias variantes? | No | Un solo detector para todo el sistema. |

Análisis de sensibilidad: el resultado depende de dos respuestas. Si la información cambiara seguido, o si el problema de riesgo no existiera, gana RAG. Las otras tres respuestas no cambian el resultado.

## 3. Técnica elegida y por qué

Elijo **PEFT para el problema de comportamiento, combinado con el RAG que ya construí para las reglas**. Todavía no la ejecuto.

PEFT gana porque el problema es de comportamiento (un sesgo constante hacia "alto"), no de información faltante, y porque cuesta menos que un fine-tuning completo: un adapter chico (`ADAPTER_SIZE_FOUR`) aprende un patrón acotado sin reentrenar todo el modelo. Descarto el fine-tuning completo porque con 16 ejemplos sobreajustaría y su costo no se justifica.

No envío el entrenamiento todavía, por un dato que el puntaje no ve: las 20 respuestas con el sesgo se generaron **sin RAG** y con `gemini-3.1-flash-lite` (el modelo del proyecto estaba saturado ese día). Las definiciones de cada nivel de riesgo ya están en `corpus/niveles_riesgo.md`. Si con ese contexto el sesgo desaparece, el problema era información faltante y PEFT sobra. Por eso el primer paso es medir, no entrenar.

## 4. Qué necesitaría para ejecutarla

1. **Verificar el problema con RAG (antes de entrenar):** repetir los 20 casos con el contexto recuperado y `gemini-3.6-flash`. Cuesta unas 20 llamadas de embeddings y 20 de generación, es decir, la cuota de un día. Si quedan 3 o más respuestas de 20 con el riesgo equivocado, sigo con el paso 2. Si no, PEFT queda descartado.
2. **Completar el dataset:** tengo 16 ejemplos etiquetados y validados (0 problemas), con 3 a 5 por nivel de riesgo. Para llegar a 200, con al menos 40 por nivel, me faltan 184 ejemplos. A 5 minutos por ejemplo son unas 15,3 horas de etiquetado, más una segunda revisión de un 20 % al azar (37 ejemplos a 2 minutos, unas 1,2 horas).
3. **Habilitar el tuning en la cuenta:** no verifiqué si mi cuenta gratuita permite enviar trabajos de tuning (la lección lo deja como paso opcional porque puede generar costo). Necesito confirmarlo y tener presupuesto para al menos 2 intentos de entrenamiento.

Fecha: 29-11-2026
