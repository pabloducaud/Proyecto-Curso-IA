# Límites de la métrica de evaluación

## Qué mide

Coincidencia de palabras entre la respuesta del modelo y una referencia que escribí a mano, contando repeticiones (precisión, cobertura y F1). Se aplicó a un detector de duplicidad de prestaciones en cuentas médicas, con 20 cuentas ficticias.

## Modos de falla conocidos

- **Una respuesta correcta puede sacar un F1 bajo.** El modelo dice lo mismo con otras palabras. Caso 18: la respuesta "No existen prestaciones duplicadas en esta cuenta, por lo que el riesgo de devolución es nulo" es correcta, pero la referencia dice "No hay duplicado porque cada radiografía corresponde a una rodilla distinta". F1 = 0.07.
- **Un error real y un acierto pueden tener el mismo F1.** Caso 15 (el modelo marcó duplicado ignorando que las fechas eran distintas) y caso 18 (respuesta correcta) dieron los dos F1 = 0.07. El número no distingue cuál está mal.
- **Ningún caso correcto se acerca a 1.0.** Las mejores respuestas de la muestra (casos 16, 11, 12 y 14) quedaron entre 0.44 y 0.54, porque el modelo agrega palabras que la referencia no tiene. Un umbral fijo como "aprobar si F1 > 0.8" rechazaría respuestas buenas.
- **El nivel de riesgo casi no pesa.** "Alto" y "medio" son una sola palabra entre muchas. Caso 12: el modelo dijo riesgo alto cuando la referencia decía medio y aun así obtuvo F1 = 0.48, parecido al caso 14 (0.44), donde el riesgo sí coincidía.
- **Los datos numéricos y los detalles se pierden.** Caso 19: la cuenta tenía tres líneas iguales y el modelo habló de "dos prestaciones duplicadas", un dato ambiguo que el F1 no marca. Casos 7 y 14: las respuestas omitieron "a la misma hora" y aun así quedaron entre los F1 más altos (0.41 y 0.44).
- **Las respuestas del tipo "no hay duplicado" salen castigadas** aunque estén bien (casos 13 y 18, F1 = 0.15 y 0.07), porque la negación se escribe con palabras muy distintas a la referencia.

Esto no es un problema del código de la métrica: es lo que corresponde a una métrica que solo cuenta palabras en común.

## Muestra revisada

20 respuestas generadas con `gemini-3.1-flash-lite` el 29-11-2026 (el modelo del proyecto, `gemini-3.6-flash`, estaba saturado ese día). F1 promedio: 0.30. Se revisaron a mano 10 casos: los 5 con F1 más bajo (casos 15, 18, 4, 13 y 19) y los 5 con F1 más alto (casos 7, 14, 12, 11 y 16), con una rúbrica de corrección factual, completitud y contradicción, y una nota por caso en `docs/revision_manual.json`. Las cuentas y las referencias son ficticias y las escribí yo; otras referencias darían otros números.

## Recomendación de uso

Usar el F1 solo para comparar en volumen dos versiones del mismo detector sobre las mismas 20 cuentas, nunca como veredicto de si una respuesta es correcta. Revisar siempre a mano las respuestas que dicen que no hay duplicados, las que fijan un nivel de riesgo y las que mencionan horas, fechas o cantidades. Un F1 bajo no significa error y un F1 alto no significa acierto: la lectura de la respuesta es la que decide.
