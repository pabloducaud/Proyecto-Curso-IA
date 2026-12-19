# Medición de latencia (RNF-01)

Fecha: 18-12-2026
Motor: real (gemini-3.6-flash, índice Chroma)
Límite: 8 segundos; se piden al menos 9 de 10 consultas por debajo.
Resultado: cumple (10 de 10 por debajo de 8 s)
Mediana: 5174 ms. Máxima: 6410 ms.
Costo estimado de las 10 consultas: 0.020705 USD (solo la generación, sin el embedding de la pregunta).

Cómo se midió: el servicio se calentó antes (como al arrancar) y cada pregunta se envió una vez a `/consulta`, en memoria, con el motor real. El tiempo es el de pared de cada respuesta. Se repite con `python -m herramientas.medir_latencia --real --escribir`, que gasta cerca de 9 llamadas a Gemini.

| N | Pregunta | HTTP | Latencia (ms) | Etapa más lenta | Tokens de entrada | Tokens de salida | Costo (USD) |
|---|----------|------|---------------|-----------------|-------------------|------------------|-------------|
| 1 | Dar paracetamol dos veces en el dia es un cobro duplicado? | 200 | 6410 | generar | 423 | 553 | 0.002391 |
| 2 | Hemograma y recuento sanguineo completo son la misma prestacion? | 200 | 5649 | generar | 446 | 577 | 0.002498 |
| 3 | Cuando un guante o una jeringa repetida se revisa como posible duplicado? | 200 | 5139 | generar | 481 | 483 | 0.002172 |
| 4 | Se pueden cobrar dos dias cama la misma fecha? | 200 | 4519 | generar | 491 | 614 | 0.002671 |
| 5 | Que nivel de riesgo tiene un duplicado evidente? | 200 | 3847 | generar | 460 | 453 | 0.002044 |
| 6 | Un electrocardiograma y un ECG se consideran la misma prestacion? | 200 | 5209 | generar | 445 | 459 | 0.002055 |
| 7 | Cuanto tiempo debe pasar entre dos sesiones de kinesiologia para que no sean duplicado? | 200 | 5600 | generar | 397 | 728 | 0.003028 |
| 8 | Cuantas anestesias generales se cobran en una misma cirugia? | 200 | 5340 | generar | 322 | 424 | 0.001832 |
| 9 | El mismo examen hecho en dos fechas distintas es un duplicado? | 200 | 4595 | generar | 432 | 451 | 0.002015 |
| 10 | Cual es la capital de Francia? | 200 | 451 | buscar | 0 | 0 | 0.000000 |
