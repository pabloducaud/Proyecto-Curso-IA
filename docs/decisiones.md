# Decisiones de arquitectura

Cada decisión dice qué se decidió, por qué, qué se descartó y qué cuesta. El README las resume; aquí está el detalle. Los identificadores no se reutilizan: si una decisión cambia, se marca como reemplazada y se crea otra.

## D-01 Dos motores con la misma interfaz, real y simulado

- **Estado:** vigente
- **Contexto:** Las pruebas, los verificadores y los escenarios de extremo a extremo no pueden depender de una clave ni de la cuota diaria de la capa gratuita de Gemini (medida en `docs/registro_rate_limit.md`), y deben dar el mismo resultado en cada corrida.
- **Decisión:** `servicio/cadena.py` define un buscador y un modelo reales (índice Chroma y Gemini) y uno simulado de cada tipo (reglas en memoria), con la misma interfaz. `MODO_SIMULADO=1` elige el simulado; por omisión se usa el real.
- **Alternativas descartadas:** Simular solo el modelo y dejar Chroma real: la búsqueda necesita embeddings y red. Un doble distinto en cada prueba: cada una inventaría el suyo y los escenarios no se podrían repetir igual.
- **Costo:** El motor simulado busca por palabras y cita la primera línea del contexto, así que no representa a Gemini: lo que se mide con él no demuestra cómo responde el modelo real. El modo real se comprobó aparte, con una clave, en Docker. Lo declara LIM-01.

## D-02 Umbral de relevancia de 0.5 en la búsqueda real

- **Estado:** vigente
- **Contexto:** Chroma siempre devuelve los fragmentos más cercanos, aunque no tengan que ver con la pregunta, y el modelo podría citar una fuente que no la responde.
- **Decisión:** El buscador real solo entrega fragmentos con relevancia de al menos `UMBRAL_RELEVANCIA` (0.5). Sin fragmentos no se llama al modelo y la respuesta es "No encuentro", con la lista de fuentes vacía.
- **Alternativas descartadas:** Sin umbral: siempre llegarían tres fragmentos y se citarían fuentes ajenas. Un umbral de 0.6: cortaría preguntas propias del dominio, cuyo mínimo medido fue 0.58.
- **Costo:** Se calibró con 13 preguntas del dominio (mínimo 0.58) y 4 ajenas (máximo 0.56): el margen es de 0.02 y son pocas preguntas, así que una pregunta legítima mal redactada podría quedar bajo el umbral.

## D-03 El análisis de una cuenta es un motor de reglas, sin modelo

- **Estado:** vigente
- **Contexto:** RF-04 pide hallazgos con nivel de riesgo. El Gate 1 lo resolvió con Gemini y en el Módulo 2 se midió que 7 de 20 respuestas tenían un riesgo distinto al de la referencia, todas diciendo "alto" (`docs/matriz_riesgos_modulo2.md`).
- **Decisión:** `servicio/analisis.py` aplica los documentos de `corpus/` sin modelo: compara primero la fecha y después el nombre, y cada hallazgo cita la regla en que se apoya.
- **Alternativas descartadas:** Pedir el análisis a Gemini: el resultado cambia entre corridas, gasta cuota y no se puede probar sin red. Usar el modelo solo para los casos dudosos: agrega costo y variabilidad sin una medida que muestre que mejora.
- **Costo:** Solo detecta lo que una regla describe y el catálogo de equivalencias tiene 5 grupos (LIM-02). Además, "pocos minutos" de `corpus/nombres_equivalentes.md` quedó interpretado como 30 minutos o menos.

## D-04 Un contrato en cada borde y errores uniformes

- **Estado:** vigente
- **Contexto:** La entrada de quien consulta no es de fiar y los componentes de la cadena deben fallar de forma que se pueda diagnosticar.
- **Decisión:** pydantic valida la pregunta y la cuenta; cada componente comprueba lo que recibe y lo que entrega (`servicio/contratos.py`); todos los errores tienen `codigo`, `mensaje` y, si aplica, `campos`, y no repiten lo que envió la persona.
- **Alternativas descartadas:** Validar solo en la ruta: un componente defectuoso pasaría datos malos al siguiente. Mensajes de error libres: cada ruta fallaría distinto y los clientes no podrían depender de ellos.
- **Costo:** Más código en cada componente, y los mensajes de pydantic salen en inglés, como se ve en el ejemplo E-05 de `docs/api.md`.

## D-05 Defensa en capas, no solo un prompt

- **Estado:** vigente
- **Contexto:** Un filtro único se evade y una instrucción en el prompt no obliga al modelo.
- **Decisión:** Un filtro revisa la entrada, otro los fragmentos recuperados y otro la salida; además se descarta la respuesta que no se apoya en los fragmentos. El registro del servidor (`docker compose logs`) solo anota códigos de regla y conteos, nunca el texto; la pregunta queda únicamente en los archivos de `logs/` (D-09 y D-10).
- **Alternativas descartadas:** Solo instrucciones en el prompt: el modelo puede ignorarlas. Solo un filtro de entrada: una orden escondida en un fragmento lo atravesaría.
- **Costo:** Las reglas leen palabras y no ven una orden disfrazada ni una afirmación sutil. Lo declaran LIM-03, LIM-04 y LIM-05, con una revisión manual semanal para las dos últimas.

## D-06 Dos contenedores: API e interfaz

- **Estado:** vigente
- **Contexto:** La interfaz es una pieza de demostración y no debe poder tocar el modelo ni la clave.
- **Decisión:** `api` e `interfaz` son dos servicios de `compose.yaml`. La interfaz solo llama a la API por la red interna de Compose.
- **Alternativas descartadas:** Una sola imagen con todo: la interfaz heredaría el acceso a la clave. Una página estática servida por la API: no ejercita la red entre servicios.
- **Costo:** Dos imágenes que mantener y un arranque que debe esperar a que la API esté sana.

## D-07 Dos archivos de dependencias

- **Estado:** vigente
- **Contexto:** La imagen de la API no necesita librerías de prueba ni las del Gate 2, y cada paquete extra agrega superficie de ataque.
- **Decisión:** `requirements.txt` trae solo lo que el servicio usa al ejecutarse; `requirements-dev.txt` lo incluye y suma las librerías de prueba y de los agentes del Gate 2.
- **Alternativas descartadas:** Un solo archivo: la imagen cargaría `pytest` y los agentes sin usarlos.
- **Costo:** Quien trabaja en el equipo debe acordarse de instalar el archivo de desarrollo: con el otro, las pruebas no se pueden ejecutar (fricción 3 y 4 de `docs/diario_de_friccion.md`).

## D-08 La referencia de la API se genera y se comprueba

- **Estado:** vigente
- **Contexto:** Un documento escrito a mano se desactualiza sin que nadie lo note, y los ejemplos que no se ejecutan terminan mintiendo.
- **Decisión:** `docs/api.md` sale de ejecutar ejemplos contra el servicio, con un entorno fijo, y `python -m herramientas.generar_api_md --comprobar` avisa si está viejo.
- **Alternativas descartadas:** Escribirlo a mano. Usar solo `/docs` de FastAPI: no explica los casos, los errores ni las reglas del análisis.
- **Costo:** Cada operación nueva exige al menos un ejemplo, y lo que no sale del contrato, como el significado de los campos de `/salud`, se escribe a mano en `evaluacion/ejemplos_api.py`.

## D-09 Registro de cada consulta con su pregunta, sin la respuesta

- **Estado:** vigente
- **Contexto:** Esta versión reemplaza a la que guardaba solo la longitud y la huella de la pregunta. El requisito R12 del curso pide que cada consulta agregue una línea a un archivo `.jsonl` con fecha, pregunta, latencia por etapa, tokens de entrada y salida y costo estimado. La primera versión de RNF-02 prohibía guardar la pregunta, porque una consulta podría traer datos de pacientes; ese requisito se ajustó para cumplir R12. En este proyecto todas las cuentas y preguntas son ficticias.
- **Decisión:** `servicio/registro.py` agrega una línea JSON por petición a `logs/consultas.jsonl` con la fecha, la pregunta, el estado, la latencia de cada etapa, los tokens y el costo; además guarda la longitud y una huella de la pregunta. Antes de escribirla oculto lo que tenga forma de clave. Nunca guardo el texto de la respuesta ni los nombres de las prestaciones de un análisis, porque R12 no los pide. Con el motor real los tokens son los que informa la API; con el simulado son una estimación y el costo es cero. Compose monta la carpeta `logs/` del proyecto en el contenedor, así el archivo se lee desde el editor; `logs/` está fuera de git y de la imagen. Si no se puede escribir el archivo, la consulta responde igual.
- **Alternativas descartadas:** Guardar solo la longitud y una huella, como la primera versión: no cumple R12. Guardar también la respuesta: R12 no la pide y duplicaría el texto expuesto. Usar solo el registro de texto del servidor: no es fácil de procesar ni de medir.
- **Costo:** Si llegaran preguntas con datos reales de pacientes, quedarían en el archivo; con datos reales habría que volver a guardar solo la huella o cifrar el archivo. El costo cubre solo la generación y no el embedding de la pregunta, y los tokens del motor simulado son aproximados.

## D-10 Registro aparte para los ataques bloqueados

- **Estado:** vigente
- **Contexto:** R-01, la inyección de prompt, sigue alta, y una persona revisa respuestas cada semana. Para esa revisión sirve ver qué se intentó y qué regla lo detectó, sin buscarlo entre todas las consultas.
- **Decisión:** Cada consulta bloqueada agrega además una línea a `logs/bloqueadas.jsonl`, en la misma carpeta que el registro de consultas, con la fecha, el motor, las reglas que saltaron y la pregunta. El registro del servidor solo anota el nombre de las reglas, sin el texto.
- **Alternativas descartadas:** Filtrar `logs/consultas.jsonl` por estado cada vez: funciona, pero no dice qué regla detectó el ataque. Escribir el ataque en el registro del servidor: mezclaría texto ajeno con los avisos y quedaría en la consola de Docker.
- **Costo:** Un segundo archivo que crece con cada ataque y que nadie poda; los patrones heredados del Gate 2 se anotan con un nombre genérico (`patron_conocido_1`, `patron_conocido_2`...), no con su significado.