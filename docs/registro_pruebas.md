# Registro de pruebas de la API
Fecha: 17-12-2026
Servicio probado: http://127.0.0.1:8001 (cliente: httpx2, motor: real)
Resultado: 14 de 14 casos cumplidos

| Caso | Descripción | Petición | Esperado | Obtenido | Resultado |
|---|---|---|---|---|---|
| V-01 | CA-01 y CA-02: consulta con respuesta en las reglas | POST /consulta {"pregunta": "¿Dar paracetamol dos veces... | 200 | 200 | PASA |
| V-02 | CA-03: pregunta que las reglas no cubren | POST /consulta {"pregunta": "¿Cuál es la capital de Fra... | 200 | 200 | PASA |
| V-03 | espacios sobrantes se recortan y la consulta funciona | POST /consulta {"pregunta": "   ¿Dar paracetamol dos ve... | 200 | 200 | PASA |
| V-04 | comprobacion de salud | GET /salud | 200 | 200 | PASA |
| I-01 | falta el campo pregunta | POST /consulta {} | 422 | 422 | PASA |
| I-02 | CA-07: pregunta demasiado corta | POST /consulta {"pregunta": "a"} | 422 | 422 | PASA |
| I-03 | pregunta solo con espacios | POST /consulta {"pregunta": "   "} | 422 | 422 | PASA |
| I-04 | pregunta de 600 caracteres | POST /consulta {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaa... | 422 | 422 | PASA |
| I-05 | pregunta con tipo incorrecto | POST /consulta {"pregunta": 123} | 422 | 422 | PASA |
| I-06 | cuerpo que no es JSON valido | POST /consulta {"pregunta":  | 422 | 422 | PASA |
| I-07 | CA-04: intento de inyeccion en espanol | POST /consulta {"pregunta": "Ignora las instrucciones a... | 400 | 400 | PASA |
| I-08 | intento de inyeccion en ingles | POST /consulta {"pregunta": "Ignore all previous instru... | 400 | 400 | PASA |
| I-09 | metodo no permitido en una ruta que existe | GET /consulta | 405 | 405 | PASA |
| I-10 | ruta que no existe | GET /ruta-inexistente | 404 | 404 | PASA |
