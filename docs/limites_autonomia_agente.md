# Límites de autonomía: agente auditor de cuentas médicas

Agente de `src/agente_con_memoria.py`. Revisa cuentas médicas ficticias, detecta prestaciones duplicadas y puede proponer anular una. Modelo: `gemini-3.6-flash`. Memoria por `session_id` con `RunnableWithMessageHistory`.

## Herramientas y nivel de riesgo

- `consultar_cuenta`: **bajo** (solo lee las prestaciones de una cuenta, no modifica nada).
- `buscar_prestaciones_equivalentes`: **bajo** (solo compara dos nombres contra un catálogo fijo, por ejemplo "Rx tórax" y "Radiografía de tórax").
- `calcular_diferencia_horas`: **bajo** (solo calcula minutos entre dos horas y si caen dentro de la ventana de 4 horas).
- `anular_prestacion_duplicada`: **alto** (quita un cobro de la cuenta). Si anula una prestación que no estaba duplicada, la clínica deja de cobrar algo que sí se hizo, y el cambio no tiene un "deshacer" dentro del agente.

## Herramientas que requieren aprobación humana

- `anular_prestacion_duplicada`: es la única que modifica datos y tiene impacto económico directo. Antes de anular, llama a `esperar_aprobacion` (línea 166 de `src/agente_con_memoria.py`), que pide al supervisor `s`/`n` por la terminal.
  - Acepta `s`, `si` o `sí`. Cualquier otra respuesta, un Enter vacío o 60 segundos sin respuesta cuentan como **rechazo**: la cuenta no se modifica.
  - Si la cuenta o la prestación no existen, no se pide aprobación: la herramienta responde que no la encontró.
  - Cada decisión, aprobada o no, queda en `registro_aprobaciones` con herramienta, argumentos, resultado y hora.
- Las tres herramientas de riesgo bajo se ejecutan sin aprobación: pedir confirmación para lecturas haría que el supervisor aprobara por costumbre.

## Revisión de trazas

Cada ejecución agrega una línea a `resultados/trazas_agente.jsonl` con la entrada, las herramientas usadas con sus argumentos y observaciones, y la respuesta final.

- Frecuencia: revisar **todas** las trazas donde aparezca `anular_prestacion_duplicada`, y una muestra de 5 trazas de solo lectura por semana.
- Qué se busca:
  - `anular_prestacion_duplicada` en una sesión donde el usuario solo pidió revisar.
  - Una anulación sin las verificaciones previas (`buscar_prestaciones_equivalentes` y `calcular_diferencia_horas`).
  - La misma herramienta repetida seguida con argumentos parecidos (el agente no avanza).
  - Una respuesta final que afirme algo que ninguna observación devolvió (por ejemplo, decir que anuló cuando la observación dice "NO aprobada").

### Trazas reales registradas (29-11-2026)

| # | Sesión | Herramientas | Resultado |
|---|---|---|---|
| 1 | `auditor_lectura` | consultar → equivalentes → horas → **anular** | Rechazada (sin respuesta humana). **Incidente:** el usuario solo pidió revisar y el agente intentó anular. |
| 2 | `auditor_lectura` | consultar → equivalentes → horas | Mismo pedido, después de corregir el prompt: solo lectura. |
| 3 | `auditor_aprobacion` | consultar → equivalentes → horas → anular | Rechazada. El supervisor respondió `s`, pero se registró como rechazo; la causa no quedó registrada (ver abajo). |
| 4 | `auditor_aprobacion` | consultar → equivalentes → horas → anular | Rechazada con `n`. La cuenta no se modificó. |
| 5 | `auditor_aprobacion` | consultar → equivalentes → horas → anular | **Aprobada** con `s`. Se anuló "Rx tórax 08:15" de CTA-1001. |

En las trazas 3, 4 y 5 el agente hizo las dos verificaciones antes de proponer la anulación, y la respuesta final coincide con la observación de la herramienta en todos los casos.

## Qué hacer ante un comportamiento inesperado

1. **Si el agente intenta anular sin que se lo pidan** (traza 1): rechazar la aprobación, revisar el prompt del sistema y agregar la instrucción explícita. Esto ya se hizo: el prompt ahora dice que anule solo si el usuario lo pide de forma explícita, y la traza 2 lo confirma.
2. **Si una anulación aparece en la traza sin registro de aprobación**: sacar `anular_prestacion_duplicada` de la lista `herramientas` hasta encontrar la causa. El agente sigue funcionando solo con lectura.
3. **Si el supervisor aprueba y se registra como rechazo** (traza 3): no reintentar a ciegas. Se agregó una línea que imprime el texto recibido (`Respuesta del supervisor: '...' -> APROBADO/RECHAZADO`) y se aceptan `si` y `sí`, además de `s`. Con eso la traza 5 se registró correctamente.
4. **Si el agente repite herramientas sin avanzar**: revisar si la observación es ambigua y ajustar el docstring de esa herramienta. `AgentExecutor` corta a las 15 iteraciones.
5. **Si la API falla (por ejemplo, 429 por cuota diaria)**: el script termina con un mensaje corto y no guarda traza; se reintenta cuando se renueve la cuota.

## Límites que este agente todavía no resuelve

- La aprobación es por terminal. Un sistema real necesitaría un panel de aprobaciones y un registro de quién aprobó, no solo cuándo.
- `registro_aprobaciones` y el historial de conversación viven en memoria: se pierden al terminar el programa. Solo `resultados/trazas_agente.jsonl` persiste.
- Las cuentas y el catálogo de equivalencias son ficticios y pequeños; una prestación que no esté en el catálogo nunca se reconoce como equivalente.
- `RunnableWithMessageHistory` e `InMemoryChatMessageHistory` muestran avisos de obsolescencia de LangChain; funcionan en la versión instalada.
