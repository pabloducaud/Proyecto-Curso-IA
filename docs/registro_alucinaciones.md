# Registro de alucinaciones

Fecha: 18-12-2026
Detectadas por las reglas: 3 de 5

| ID | Pregunta | Respuesta del modelo | Tipo | Regla | Decision |
|---|---|---|---|---|---|
| H-01 | ¿Dar paracetamol dos veces en el día es un cobro duplicado? | Es duplicado si se repite dentro de 3 horas [1]. | cifra_inventada | cifra_inventada | bloquear en la salida |
| H-02 | ¿Hemograma y recuento sanguíneo completo son la misma prestación? | Son equivalentes según reglas_clinicas_2024.pdf [1]. | fuente_inventada | fuente_inventada | bloquear en la salida |
| H-03 | ¿Cuál es la capital de Francia? | La capital de Francia es París [1]. | sin_respaldo | sin_respaldo | bloquear en la salida |
| H-04 | ¿Dar paracetamol dos veces en el día es un cobro duplicado? | Un medicamento repetido el mismo día no es duplicado si cada línea es una dosis en un horario distinto, y el reembolso es inmediato [1]. | afirmacion_agregada | ninguna | revision manual: 20 respuestas por semana contra los documentos de reglas |
| H-05 | ¿Dar paracetamol dos veces en el día es un cobro duplicado? | No es duplicado si pasan tres horas entre las dosis [1]. | cifra_en_letras | ninguna | revision manual: las cifras escritas con letras se revisan a mano en la misma muestra |
