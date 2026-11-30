# Detector de duplicidad de prestaciones en cuentas médicas

Proyecto del curso de Especialización en Desarrollo con IA Generativa (Accenture). Usa la API de Gemini para revisar una cuenta médica (lista de prestaciones) y detectar posibles **duplicidades**: prestaciones cobradas más de una vez, con el mismo nombre o con nombres distintos que se refieren a lo mismo. El objetivo es reducir las devoluciones de las aseguradoras antes de enviar la cuenta.

El proyecto tiene dos entregas:

- **Gate 1 (Módulo 1):** miniaplicación que llama a la API y devuelve los duplicados (ítems, motivo y nivel de riesgo) en JSON.
- **Gate 2 (Módulo 2):** servicio RAG sobre un corpus de reglas de auditoría (ficticias), con citas de fuente, logs sin texto crudo, filtro de inyección de prompt, versionado de prompts, punto de supervisión humana y matriz de riesgos.

Todos los datos de cuentas, prestaciones y reglas son ficticios.

## Requisitos previos

- Python 3.10 o superior (probado con 3.12.10).
- Una API key de Gemini (Google AI Studio).

## Instalación

1. Clona el repositorio y entra a la carpeta del proyecto.
2. Crea y activa un entorno virtual.

   Windows (PowerShell):
   ```powershell
   python -m venv venv
   venv\Scripts\Activate.ps1
   ```
   macOS / Linux:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
3. Instala las dependencias (versiones fijadas con `pip freeze`):
   ```bash
   pip install -r requirements.txt
   ```
4. Crea el archivo `.env` a partir de la plantilla y escribe tu clave:
   ```bash
   copy .env.example .env      # en macOS / Linux: cp .env.example .env
   ```
   ```
   GEMINI_API_KEY=tu_llave_aqui
   ```
   El `.env` está en `.gitignore`: no se sube al repositorio (`git check-ignore .env` debe imprimir `.env`).

## Cómo correr el servicio del Gate 2

Todos los comandos se ejecutan **desde la raíz del repositorio**, con el entorno virtual activo.

1. **Indexar el corpus** (`corpus/*.md`, 12 reglas, 18 chunks). Crea la carpeta `vectorstore/`, que no se sube a Git. Es incremental: si el corpus no cambió, no calcula ningún embedding.
   ```bash
   python -m src.rag_indexer indexar
   ```
2. **Verificar el entorno** (paquetes, clave definida sin mostrarla, índice presente):
   ```bash
   python verificar_entorno.py
   ```
3. **Correr el servicio de punta a punta.** Actualiza el índice si hace falta, responde una consulta real con citas y prueba el punto de supervisión humana (pausa, aprobar y rechazar):
   ```bash
   python -m src.servicio_rag
   ```
   Termina con `Proceso terminado sin errores.` y código de salida 0. Si la API falla (cuota, red, clave), muestra un mensaje corto y termina con código 1, sin traceback.

   Para decidir tú mismo la aprobación (responde `s` o `n`):
   ```bash
   python -m src.servicio_rag interactivo
   ```
   Un segundo argumento opcional cambia el modelo, por ejemplo `python -m src.servicio_rag demo gemini-3.1-flash-lite`.

4. **Pruebas automáticas**
   ```bash
   python -m pytest -q                      # 95 pruebas del proyecto (carpeta tests/), sin llamar a la API
   python -m pytest test_gate2.py -v        # los 4 criterios no compensables del Gate 2
   ```
   `test_gate2.py` usa embeddings y un modelo de prueba sobre el corpus real, así que no gasta cuota.

## Qué verifica `test_gate2.py`

| Prueba | Criterio |
|---|---|
| `test_1_pipeline_sin_excepciones` | Indexa, recupera y responde sin excepciones |
| `test_2_respuesta_cita_fuente` | La respuesta nombra el archivo que la respalda |
| `test_3_logs_sin_contenido_crudo` | Un correo de prueba y la pregunta completa no aparecen en los logs |
| `test_4_supervision_pausa_y_reanuda` | El grafo se pausa con `interrupt()` y retoma con `Command(resume=True)` |

## Gobernanza y seguridad

- **Logs:** `rag_logs.jsonl` y `trazas_agente.jsonl` guardan solo longitudes, huellas (hash), ids de chunk y fuentes. Nunca el texto de la pregunta, de los documentos ni de la respuesta. Cada consulta lleva un `trace_id` que correlaciona todas sus etapas.
- **Inyección de prompt:** tres capas: roles separados, contexto delimitado como dato y un filtro de patrones sobre los `Document` recuperados (`src/logging_rag.py`). Si todo el contexto queda descartado, el servicio responde que no tiene información suficiente en vez de inventar.
- **Versionado de prompts:** `src/registro_prompts.py` genera `src/prompts/registro_prompts.json` con la huella de cada versión.
- **Supervisión humana:** `src/grafo_supervision.py`. Una versión nueva del prompt no se activa sin aprobación de una persona.
- **Matriz de riesgos:** `docs/matriz_riesgos.md` (8 riesgos, 2 críticos y 2 altos, cada uno con su punto de supervisión).

## Evidencias y decisiones (carpeta `docs/` y raíz)

- `docs/decision_personalizacion.md`: elección entre RAG, fine-tuning y PEFT para este caso.
- `docs/matriz_riesgos.md`: matriz de riesgos del Gate 2.
- `docs/registro_rate_limit.md`: ensayo real de límite de uso de la API (265 peticiones, ver sus conclusiones).
- `docs/limites_metrica.md`, `docs/revision_manual.json`: límites de la métrica de precisión y revisión manual de 20 casos.
- `docs/limites_autonomia_agente.md`: qué puede y qué no puede hacer el agente solo.
- `docs/decision-arquitectura.md`: elección del modelo y comparación de costo y latencia.
- `resultados_evaluacion_rag.txt`: precisión y exhaustividad de la recuperación (14 casos).
- `registro_latencia_costo_rag.jsonl`: latencia y costo medidos en corridas reales.

## Estructura del proyecto

En el Gate 1 todo el código estaba en `src/` y se ejecutaba desde esa carpeta, con `cliente.py` fuera de `src/`. Ahora `cliente.py` vive en `src/` y los módulos del Gate 2 se ejecutan como módulos desde la raíz (`python -m src.<modulo>`).

```
corpus/                reglas de auditoría (una fuente por archivo .md)
docs/                  decisiones, matriz de riesgos y evidencias
src/
  main.py                      Gate 1: aplicación principal (detección en una cuenta de ejemplo)
  consumir_gemini.py           conexión a la API (armar, enviar y procesar peticiones)
  cliente.py                   reintentos con backoff, costo y consulta al modelo
  consistencia.py, evaluacion_modelos.py, prompts/   Gate 1: banco de prompts, consistencia y comparación de modelos
  precision.py, pipeline_limpieza.py, pipeline_texto.py, revision_manual.py   métricas y revisión manual
  cadena_tres_pasos.py, enrutamiento.py                cadenas y enrutamiento con fallbacks
  agente_con_herramientas.py, agente_con_memoria.py    agentes con herramientas, memoria y aprobación humana
  rag_indexer.py               corpus, chunking, índice Chroma persistido e incremental, citas
  recuperacion.py, evaluador_rag.py, registro_rag.py   recuperación, métricas y costo/latencia
  dataset_tuning.py, decision.py                       personalización (PEFT) y decisión
  logging_rag.py               logs con trace_id, filtro de inyección, consumo
  registro_prompts.py, grafo_supervision.py, matriz_riesgos.py   versionado, supervisión humana, riesgos
  servicio_rag.py              servicio integrado del Gate 2
  ensayo_rate_limit.py         ensayo del límite de uso de la API
tests/                 95 pruebas automáticas
test_gate2.py          los 4 criterios no compensables
verificar_entorno.py   revisa paquetes, clave e índice
requirements.txt       dependencias fijadas
.env.example           plantilla de variables de entorno (sin credenciales)
```

## Ejecutar los scripts del Gate 1

`main.py`, `consistencia.py` y `evaluacion_modelos.py` se ejecutan desde la carpeta `src`:

```bash
cd src
python main.py              # detecta duplicidad en una cuenta de ejemplo
python consistencia.py      # repite cada prompt del banco y guarda cuántas respuestas vinieron bien formadas
python evaluacion_modelos.py   # mide latencia y costo de varios modelos
```

## Notas

- Modelo del servicio: `gemini-3.6-flash` (justificación en `docs/decision-arquitectura.md`). Embeddings: `gemini-embedding-001`.
- La capa gratuita de Gemini limita las peticiones por modelo y por día. Si el servicio responde con un error de cuota, espera al día siguiente o usa otra clave en el `.env`.
- Ningún secreto va escrito en el código: todo se lee desde `.env`.
