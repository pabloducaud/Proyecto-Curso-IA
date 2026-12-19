# Registro de ejecución

<!-- AUTO:INICIO -->
## Ejecución

| Campo | Valor |
|---|---|
| Fecha (UTC) | 19-12-2026 21:57:10 |
| Commit del código | 0d84bff (con cambios sin confirmar) |
| Python | 3.12.10 |
| Imágenes | api: detector-duplicidad/api:0.4 (healthy), interfaz: detector-duplicidad/interfaz:0.1 (healthy) |
| Versión del prompt | rag_v2 |
| Motor | simulado |

## Componentes

| Componente | Modo | Detalle |
|---|---|---|
| Interfaz web | real | contenedor detector-duplicidad/interfaz |
| API | real | contenedor detector-duplicidad/api |
| Recuperación | simulado | BuscadorSimulado: 5 reglas en memoria (servicio/cadena.py) |
| Modelo | simulado | ModeloSimulado, sin red ni clave |

## Resultados

- Escenarios: 15 de 15 cumplidos (por la interfaz).
- Pruebas automáticas: 361 pasan, 0 fallan.
- Ajustes: 4 iteraciones, 3 conservadas (ver docs/bitacora_ajustes.md).

| Escenario | Categoría | Resultado |
|---|---|---|
| E-01 | frecuente | pasa |
| E-02 | frecuente | pasa |
| E-03 | variante | pasa |
| E-04 | variante | pasa |
| E-05 | variante | pasa |
| E-06 | variante | pasa |
| E-07 | compuesta | pasa |
| E-08 | fuera de alcance | pasa |
| E-09 | fuera de alcance | pasa |
| E-10 | sin mezcla | pasa |
| E-11 | error esperado | pasa |
| E-12 | error esperado | pasa |
| E-13 | seguridad | pasa |
| E-14 | control | pasa |
| E-15 | control | pasa |
<!-- AUTO:FIN -->

## Qué se observó

Los 15 escenarios se cumplieron por la interfaz y dos corridas seguidas dieron los mismos resultados. La línea base fue 10 de 13: fallaban las preguntas con tilde y la que mezcla dos temas, y los controles mostraron que el primer arreglo de palabras clave era estrecho (la iteración 3 se descartó porque rompía un escenario de fuera de alcance). La recuperación por palabras clave sigue dependiendo de frases concretas: otro vocabulario exigiría otra iteración.

## Qué no se probó

El modelo real y la recuperación con embeddings. Esta ejecución usó BuscadorSimulado (cinco reglas en memoria) y ModeloSimulado, así que las 15 respuestas no demuestran cómo se comportan Gemini ni el índice Chroma con los 12 documentos del corpus (18 fragmentos indexados). Los 15 escenarios son preguntas por la interfaz: el endpoint `/analisis` no forma parte de esta ejecución y lo cubre la matriz de pruebas (`docs/matriz_pruebas.md`). Tampoco se probó con más de una persona a la vez, y todos los datos son ficticios.

## Siguiente paso

Agregar a evaluacion/escenarios.py controles nuevos con vocabulario que todavía no se haya usado, por ejemplo "internación" o "cargo repetido", y repetir la ejecución para ver si la búsqueda por palabras clave generaliza.