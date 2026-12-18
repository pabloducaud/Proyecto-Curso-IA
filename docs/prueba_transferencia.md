# Prueba de transferencia

Fecha: 18-12-2026
Lector: Pablo Ducaud (autorrevision), en Windows 11 con PowerShell 5.1
Meta: llegar a la primera respuesta en 30 minutos o menos y sin preguntas al autor.
Huella del registro: ec91a2ed9864

## Método y su límite

Sin companero disponible. Cada pasada sigue README.md y docs/api.md al pie de la letra sobre una copia limpia del proyecto, con un entorno virtual nuevo, y los comandos los ejecuta un script. Los tiempos son reales. Las preguntas al autor no se pueden medir porque autor y lector son la misma persona: se registran en 0. Esta prueba no reemplaza a un lector distinto.

## Pasadas

| Pasada | Minutos | Preguntas al autor | Resultado | Nota |
|--------|---------|--------------------|-----------|------|
| 1 | 6.5 | 0 | cumple | 6.3 min de instalacion y 0.2 min de las cinco tareas |
| 2 | 9.4 | 0 | cumple | 9.0 min de instalacion (el equipo estaba ocupado con otras pruebas) y 0.4 min de las cinco tareas; sin observaciones nuevas |

## Observaciones

| ID | Pasada | Momento | Qué pasó | Causa | Arreglo | Estado |
|----|--------|---------|----------|-------|---------|--------|
| T-01 | 1 | consultar el plazo (tarea 2) | Pegue el primer bloque de E-02 de docs/api.md, un curl con barras invertidas, en PowerShell y fallo: "No se encuentra ningun parametro de posicion que acepte el argumento". El bloque de Python que va debajo si funciono. | entorno | Una nota al inicio de docs/api.md dice que los bloques de curl son para macOS, Linux y Git Bash y que en PowerShell se use el de Python. | resuelta |
| T-02 | 1 | hacer preguntas (tarea 5) | Pregunte en ingles, "What is the rule for charging the same exam twice?", y la respuesta fue "No encuentro esa informacion". | producto | Se declara como limitacion: el motor simulado solo reconoce palabras clave en espanol. | declarada |
| T-03 | 1 | hacer preguntas (tarea 5) | Pregunte "Se puede cobrar dos veces la internacion del mismo dia?" y la respuesta fue "No encuentro": internacion no es una palabra clave aunque el corpus trata ese tema. | producto | Es la misma limitacion: el motor simulado no entiende sinonimos. | declarada |
| T-04 | 1 | hacer preguntas (tarea 5) | No habia forma de saber que temas puede responder el servicio ni con que palabras, asi que no supe si los dos "No encuentro" eran un fallo o lo esperado. | documentacion | docs/api.md lista, en la operacion /consulta, los documentos y las palabras que activa cada uno, y dice que el motor real no se ha medido con otros idiomas. | resuelta |
