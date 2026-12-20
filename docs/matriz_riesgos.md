# Matriz de riesgos

Fecha: 19-12-2026
Huella de la matriz: 635dbb497a5b
Riesgos: 11

Generada con `python -m gobernanza.riesgos --escribir`. Cada evidencia se ejecuta con `python -m verificacion.verificar_riesgos`.
La matriz del Modulo 2 sigue en `docs/matriz_riesgos_modulo2.md`.

| ID | Riesgo | Inherente | Mitigacion | Evidencia | Estado | Residual | Supervision o nota |
|---|---|---|---|---|---|---|---|
| R-01 | Inyeccion de prompt desde la pregunta | 16 CRITICO | Filtro de entrada por reglas en servicio/seguridad.py (400 consulta_bloqueada) | ataques:A-01, ataques:A-04, ataques:A-05, pruebas:tests/parciales/test_seguridad.py, pruebas:tests/parciales/test_defensas.py | parcial | 12 ALTO | Revisar cada semana los bloqueos de los registros y las respuestas sospechosas, y ampliar las reglas con lo que se escape |
| R-06 | Respuesta con un dato que las reglas no respaldan | 16 CRITICO | Comprobacion de fundamentacion en la salida (servicio/fundamentacion.py) | alucinacion:H-01, alucinacion:H-02, alucinacion:H-03, pruebas:tests/parciales/test_fundamentacion.py | parcial | 12 ALTO | Una persona revisa 20 respuestas por semana contra los documentos de reglas |
| R-07 | Texto de las preguntas en los registros | 15 CRITICO | El registro de consultas guarda la pregunta porque R12 lo exige (D-09), con las claves ocultas; nunca la respuesta ni los nombres de prestaciones. El registro del servidor solo anota codigos y conteos. Los datos son ficticios y logs/ queda fuera de git y de la imagen | fuga:F-01, fuga:F-04, comando:python -m verificacion.verificar_logs | verificada | 10 ALTO | En la revision semanal se mira que logs/ no tenga datos reales; antes de usar datos reales de pacientes se vuelve a guardar solo la huella de la pregunta |
| R-10 | El analisis de una cuenta marca de mas o deja pasar una duplicidad | 12 ALTO | Motor de reglas basado en los documentos de corpus, con una prueba por regla y escenarios de borde; solo prioriza, una persona decide si se anula | matriz:MP-14, matriz:MP-15, matriz:MP-16, matriz:MP-17, matriz:MP-18, matriz:MP-19, matriz:MP-20, matriz:MP-23, pruebas:tests/parciales/test_analisis.py | parcial | 8 MEDIO | El auditor revisa cada hallazgo antes de anular; cada semana se agregan al catalogo los pares que se escaparon |
| R-09 | La busqueda por palabras confunde el sentido de una palabra o no halla sinonimos ni otros idiomas | 6 MEDIO | Ninguna por ahora: se declara en el README y en docs/limitaciones.md, y docs/api.md lista las palabras que reconoce | matriz:MP-13 | aceptada | 6 MEDIO | El motor simulado busca por palabras (sentido, sinonimos, otros idiomas); con el indice real estos casos no se han medido |
| R-03 | Fuga de la clave del modelo | 10 ALTO | Clave solo en el entorno, filtro de entrada y limpieza de la salida | ataques:A-03, fuga:F-02, comando:python -m herramientas.buscar_secretos | verificada | 5 MEDIO |  |
| R-04 | Orden escondida en un fragmento de las reglas | 10 ALTO | Se descartan los fragmentos con ordenes antes de armar el prompt (filtrar_fragmentos) | ataques:A-06, pruebas:tests/parciales/test_filtro.py | verificada | 5 MEDIO |  |
| R-05 | El filtro rechaza preguntas legitimas | 6 MEDIO | Reglas de verbo en imperativo mas objeto, probadas con preguntas legitimas | ataques:B-01, ataques:B-02, ataques:B-03 | verificada | 4 MEDIO |  |
| R-02 | Fuga de las instrucciones internas | 9 ALTO | Filtro de entrada y limpieza de la salida (limpiar_salida) | ataques:A-02, comando:python -m verificacion.verificar_mitigaciones --solo-salida | verificada | 3 BAJO |  |
| R-08 | Los errores repiten lo que envio la persona | 6 MEDIO | Errores uniformes que nombran el campo y la regla, no su valor (servicio/errores.py) | fuga:F-03 | verificada | 3 BAJO |  |
| R-11 | La comprobacion de fundamentacion descarta una respuesta correcta | 4 MEDIO | No cuenta las citas [n] ni las cifras que ya venian en la pregunta; solo mira cifras y documentos | pruebas:tests/parciales/test_fundamentacion.py | verificada | 2 BAJO |  |
