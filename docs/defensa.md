# Guion de la defensa técnica

Duración total: 8 minutos, más las preguntas. Se habla a 130 palabras por minuto; la demo se hace, no se lee. Cada cifra y cada identificador de este guion se comprueban con `python medir_guion.py`.

## 1. Problema (1 min)

El equipo de auditoría de una clínica privada en Chile revisa a mano unas 40 cuentas médicas por día antes de enviarlas a las aseguradoras. Cada revisión toma cerca de 20 minutos y el resultado depende de quién la haga. Las aseguradoras devuelven alrededor de una de cada diez cuentas por prestaciones cobradas dos veces, y eso retrasa el cobro. Construí un servicio que entrega, en menos de un minuto, los posibles duplicados de una cuenta con su nivel de riesgo y la regla que lo respalda, y responde preguntas sobre esas reglas citando el documento. Lo que más pesa es que no invente: si las reglas no cubren algo, lo dice. El alcance es acotado: datos ficticios y sin conexión al sistema real de cuentas.

## 2. Arquitectura (2 min)

El servicio es una API con FastAPI y tres operaciones: salud, consulta y análisis de una cuenta. La interfaz web corre en otro contenedor y solo habla con la API; los dos arrancan con Docker compose y la interfaz espera a que la API esté sana (D-06). Una pregunta atraviesa cuatro capas: un filtro rechaza las órdenes hostiles; la búsqueda recupera fragmentos de las reglas, con un umbral de relevancia para no citar fuentes ajenas (D-02); el modelo redacta la respuesta; y una comprobación de salida descarta las cifras y los documentos que los fragmentos no respaldan (D-05). Hay dos motores con la misma interfaz: el real, con Chroma y Gemini, y uno simulado, para que las pruebas no dependan de la red ni de la cuota (D-01). Con el motor real y sin clave, el servicio responde 503 en vez de contestar con otro motor. El análisis de una cuenta no usa modelo: aplica las reglas del corpus y cada hallazgo cita la suya (D-03). Cada borde tiene un contrato y los errores siempre tienen la misma forma (D-04). La referencia de la API se genera ejecutando 12 ejemplos reales, y un comando avisa si queda vieja (D-08). En total hay 309 pruebas automáticas.

## 3. Riesgos y límites (2 min)

La matriz tiene 11 riesgos. Dos siguen en nivel alto aunque tienen mitigación, y quiero empezar por ellos. R-01, la inyección de prompt: el filtro de entrada rechaza los ataques que probé, pero una orden disfrazada con guiones lo evade (LIM-03). R-06, la respuesta con un dato que las reglas no respaldan: la comprobación detecta cifras y documentos ajenos, pero no una afirmación agregada a una respuesta correcta (LIM-04) ni una cifra escrita en letras (LIM-05). Para ambos hay revisión humana semanal, no una solución definitiva. Otros riesgos quedaron aceptados: el motor simulado busca por palabras, no distingue el sentido ni reconoce sinónimos ni otros idiomas (LIM-01 y LIM-06), y el catálogo de equivalencias del análisis es corto (LIM-02). La prueba de transferencia, que seguí al pie de la letra sobre una copia limpia, mostró lo de los sinónimos (T-02). En total son 6 limitaciones declaradas, cada una con su origen, su riesgo y lo que se decidió.

## 4. Demo (2 min)

- PASO-1 Servicio vivo
- PASO-2 Una respuesta con su fuente
- PASO-3 El análisis de una cuenta
- PASO-4 Un error uniforme
- PASO-5 Un ataque rechazado
- PASO-6 Una limitación a la vista
- PASO-7 Una falla honesta sin modelo

## 5. Cierre (1 min)

Con una semana más haría tres cosas: registrar cada consulta en un archivo con la latencia de cada etapa, los tokens y el costo, que la ficha pide y todavía no existe; medir la latencia de diez consultas contra el límite de ocho segundos; y ampliar el catálogo de equivalencias y las palabras del motor simulado con los casos que aparezcan. Lo que no cambiaría es la decisión de que el servicio falle a la vista en vez de responder con algo inventado. Entrego un servicio que funciona de punta a punta, está probado y dice con claridad lo que no hace. Quedo abierto a preguntas: cada decisión está en `docs/decisiones.md` con sus alternativas y su costo.

## Diapositivas

| N | Sección | Qué muestra |
|---|---------|-------------|
| 1 | Problema | El costo de hoy: 40 cuentas al día, 20 minutos cada una y una de cada diez devuelta |
| 2 | Arquitectura | Dos contenedores y las cuatro capas por las que pasa una pregunta |
| 3 | Arquitectura | Las ocho decisiones y lo que cuesta cada una |
| 4 | Riesgos | Los dos riesgos altos y las seis limitaciones |
| 5 | Demo | Siete pasos en la terminal |
| 6 | Cierre | Qué sigue y preguntas |
