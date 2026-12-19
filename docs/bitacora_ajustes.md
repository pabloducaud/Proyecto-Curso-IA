# Bitácora de ajustes

Cada fila es un intento de mejorar la ejecución de extremo a extremo (18-12-2026). Se mide siempre con los mismos escenarios (`evaluacion/escenarios.py`), por la interfaz y con el motor simulado, después de reconstruir la composición. Antes de cada cambio se escribió la prueba parcial que lo exige y se comprobó que fallaba.

| Iteración | Qué falló | Palanca | Cambio | Antes | Después | Decisión |
|---|---|---|---|---|---|---|
| 1 | E-04 y E-05: las preguntas con tilde ("día cama", "radiografía") no encontraban nada; buscar devolvía 0 fragmentos | configuración (normalización de la pregunta) | quitar las tildes de la pregunta antes de buscar | 10 de 13 | 12 de 13 | conservar |
| 2 | E-07: una pregunta con dos temas se respondía solo con el primer fragmento | prompt (instrucción del sistema, versión rag_v2) | pedir usar todo el contexto pertinente y citar cada fragmento | 12 de 13 | 13 de 13 | conservar |
| 3 | E-14 (control): "hospitalización" no encontraba la regla de día cama | configuración (palabras clave) | agregar la raíz "hospitaliz" a las palabras de día cama: arregló E-14 pero rompió E-09, que ahora citaba día cama | 14 de 15 | 14 de 15 | descartar |
| 4 | E-14 (control): "hospitalización" no encontraba la regla de día cama | configuración (palabras clave) | agregar las frases "dia de hospitalizacion" y "dias de hospitalizacion" en lugar de la raíz | 14 de 15 | 15 de 15 | conservar |

## Qué se aprendió

- Las iteraciones 1 y 2 salieron de fallas de la línea base (10 de 13). Los escenarios de control (E-14 y E-15) se escribieron después de ajustar y mostraron que el primer arreglo era estrecho.
- La iteración 3 fue un intento que se midió y se descartó, y se conserva en esta bitácora: una raíz demasiado amplia ("hospitaliz") arregló un caso y rompió el escenario que protege contra responder lo que las reglas no cubren. La prueba `test_hablar_de_hospitalizacion_sin_dias_no_trae_la_regla_de_dia_cama` evita volver a cometerlo.
- E-14 dejó de ser un control en cuanto se usó para ajustar. Para la próxima ronda hacen falta controles nuevos.
