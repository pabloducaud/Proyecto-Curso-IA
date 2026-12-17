# Revisión del alcance
Revisor: Pablo Ducaud (autorrevisión)
Fecha: 17-12-2026

- Hallazgo 1 (criterio 4): CA-03 pide "fuentes" vacía ante una pregunta fuera de las reglas, pero la búsqueda por similitud siempre devuelve fragmentos; sin un umbral de relevancia el criterio no se puede cumplir.
  Decisión: aceptado. Cambio: H2 ahora incluye un umbral de relevancia y CA-03 exige además 0 tokens de salida en el registro.

- Hallazgo 2 (criterio 4): CA-04 dice "no se registra ninguna llamada al modelo", pero el registro no guarda texto, así que no está claro dónde se observa.
  Decisión: aceptado. Cambio: CA-04 ahora exige que el registro de esa consulta muestre 0 tokens de entrada y de salida.

- Hallazgo 3 (criterio 5): H6 reúne pruebas, README, ensayo de la defensa y video en 9 h y solo se comprueba con CA-08 (latencia).
  Decisión: aplazado. Se desglosa en tareas al terminar H5, cuando se conozcan las horas reales que quedan.

Acierto: los criterios de los RNF reutilizan los números del requerimiento (8 segundos, 9 de 10, 12 de 13), así que no hay que reinterpretarlos, y hay casos negativos (CA-03, CA-04, CA-06, CA-07).
