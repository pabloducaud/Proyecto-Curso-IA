# Guion de la defensa técnica

Duración total: 5 minutos, más las preguntas. La demo se realiza, no se lee este guón, es solo referencial para mí (PD). Cada cifra y cada identificador de este guion se comprueban con `python medir_guion.py`.

## 1. Problema (1 min)

En una clínica privada en Chile, el equipo de auditoría revisa a mano unas 40 cuentas médicas al día antes de enviarlas a las aseguradoras. Cada una toma cerca de 20 minutos, y el resultado depende de quién la revise. Buscan prestaciones cobradas dos veces, y las aseguradoras devuelven más o menos una de cada diez cuentas por eso. Cada devolución retrasa el cobro. Hice un servicio que, en menos de un minuto, muestra los posibles duplicados de una cuenta con su nivel de riesgo y la regla que los respalda, y que también responde preguntas sobre esas reglas. Lo que más me importaba es que no invente: si no sabe, lo dice. Trabajé con datos ficticios y sin conectarme al sistema real de la clínica.

> (Trabajo realmente en una clínica donde este es un problema real, por lo que esta solución busca resolver algo real no ficticio, solo no use datos reales de paciente ni de la clínica por confidencialidad)

## 2. Arquitectura (1 min)

Es una API hecha con FastAPI, en un contenedor Docker, y aparte una pantalla web sencilla que solo habla con la API (D-06). Cuando llega una pregunta, pasa por cuatro pasos: primero se rechazan las órdenes hostiles; después se buscan las reglas relacionadas, con un mínimo de relevancia para no citar cosas ajenas (D-02); luego el modelo redacta; y al final compruebo que no haya cifras ni documentos que las reglas no respalden (D-05). Hay dos motores: uno real, con Chroma y Gemini, y otro simulado para probar sin red ni costo (D-01). El análisis de cuentas no usa modelo, aplica las reglas directamente (D-03). Tiene 331 pruebas, y cada consulta queda anotada sin guardar su texto (D-09).

## 3. Riesgos y límites (1 min)

La matriz tiene 11 riesgos y quiero partir por los dos que siguen altos. El primero, R-01, es la inyección de prompt: el filtro frena los ataques que probé, pero una orden escondida con guiones se le escapa (LIM-03). El segundo, R-06, es una respuesta con un dato que las reglas no respaldan: detecto cifras y documentos inventados, pero no una frase agregada que suene razonable (LIM-04) ni una cifra escrita con letras (LIM-05). Para los dos, una persona revisa respuestas cada semana. También sé que no entiende sinónimos ni otros idiomas, y lo vi yo mismo al probar el README sobre una copia limpia (T-02). En total declaré 6 limitaciones.

## 4. Demo (1.5 min)

> La demo será el video que grabaré y seguirá estos pasos para lograr realizarlo en 5 minutos como se solicito en clases.

- PASO-1 Servicio vivo
- PASO-2 Una respuesta con su fuente
- PASO-3 El análisis de una cuenta
- PASO-4 Un ataque rechazado
- PASO-5 Una falla clara sin modelo

## 5. Cierre (0.5 min)

Con una semana más ampliaría el catálogo de nombres equivalentes y probaría con Gemini los sinónimos y otros idiomas, que todavía no medí. Lo que no cambiaría es que el servicio avise cuando no puede, en vez de inventar. Acá como no es en vivo no quedará espacio a preguntas.

## Diapositivas

| N | Sección | Qué muestra |
|---|---------|-------------|
| 1 | Problema | El costo de hoy: 40 cuentas al día, 20 minutos cada una y una de cada diez devuelta |
| 2 | Arquitectura | Las piezas y el camino de una pregunta, con las decisiones que lo explican |
| 3 | Riesgos | Los dos riesgos altos y las seis limitaciones |
| 4 | Demo | Cinco pasos en la terminal |
| 5 | Cierre | Qué sigue y preguntas |

> Es una referecnia de como armaría la diapositiva si me es solicitada a futuro, no esta construida.