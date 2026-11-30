# Registro de ensayo de rate limit

## Corrida del 29-11-2026 21:00:06

- Modelo ensayado: gemini-3.1-flash-lite (API gratuita de Gemini)
- Peticiones enviadas: 25 (maximo permitido en el ensayo: 25)
- Respuestas 200: 25
- Primer 429: no ocurrio dentro del maximo
- Latencia por peticion (ms): minimo 1607, mediana 2063, maximo 2879

| N | Codigo | Estado | Retry-After | Latencia (ms) |
|---|---|---|---|---|
| 1 | 200 | - | - | 2144 |
| 2 | 200 | - | - | 1662 |
| 3 | 200 | - | - | 1720 |
| 23 | 200 | - | - | 2353 |
| 24 | 200 | - | - | 2810 |
| 25 | 200 | - | - | 2879 |
| ... | solo muestro las 3 primeras, las 3 ultimas y toda peticion que no fue 200 | | | |

Mi cliente frente al limite (con_reintento, 3 intentos, espera base 2 s):
- No se ejecuto: el limite no se alcanzo, asi que no hay nada que medir.

## Corrida del 29-11-2026 21:07:31

- Modelo ensayado: gemini-3.1-flash-lite (API gratuita de Gemini)
- Peticiones enviadas: 120 (maximo permitido en el ensayo: 120)
- Respuestas 200: 120
- Primer 429: no ocurrio dentro del maximo
- Latencia por peticion (ms): minimo 1231, mediana 1918, maximo 3384

| N | Codigo | Estado | Retry-After | Latencia (ms) |
|---|---|---|---|---|
| 1 | 200 | - | - | 1455 |
| 2 | 200 | - | - | 2028 |
| 3 | 200 | - | - | 2099 |
| 118 | 200 | - | - | 2188 |
| 119 | 200 | - | - | 2107 |
| 120 | 200 | - | - | 1878 |
| ... | solo muestro las 3 primeras, las 3 ultimas y toda peticion que no fue 200 | | | |

Mi cliente frente al limite (con_reintento, 3 intentos, espera base 2 s):
- No se ejecuto: el limite no se alcanzo, asi que no hay nada que medir.

## Corrida del 29-11-2026 21:07:38

- Modelo ensayado: gemini-3.1-flash-lite (API gratuita de Gemini)
- Peticiones enviadas: 120 (maximo permitido en el ensayo: 120)
- Respuestas 200: 120
- Primer 429: no ocurrio dentro del maximo
- Latencia por peticion (ms): minimo 1148, mediana 1932, maximo 3338

| N | Codigo | Estado | Retry-After | Latencia (ms) |
|---|---|---|---|---|
| 1 | 200 | - | - | 2668 |
| 2 | 200 | - | - | 2258 |
| 3 | 200 | - | - | 2184 |
| 118 | 200 | - | - | 1883 |
| 119 | 200 | - | - | 1899 |
| 120 | 200 | - | - | 2073 |
| ... | solo muestro las 3 primeras, las 3 ultimas y toda peticion que no fue 200 | | | |

Mi cliente frente al limite (con_reintento, 3 intentos, espera base 2 s):
- No se ejecuto: el limite no se alcanzo, asi que no hay nada que medir.

## Conclusion (escrita a mano, a partir de las tres corridas de arriba)

- Con la clave que use en este ensayo, el modelo `gemini-3.1-flash-lite` respondio 200 a las 265 peticiones (25 + 120 + 120), sin ningun 429. Por eso `con_reintento` no se pudo ensayar contra un limite real en esta sesion y no invento ese dato.
- Las corridas de las 21:07:31 y 21:07:38 terminaron con 7 segundos de diferencia y cada una dura unos 4 minutos: las lance dos veces por error y corrieron a la vez. Aun asi el modelo no limito ninguna.
- Si vi un limite real antes, el 29-11-2026, al ejecutar el agente auditor (`python -m src.agente_con_memoria`) con la clave anterior. El mensaje fue `429 RESOURCE_EXHAUSTED: Generate content requests per day limit exceeded on Free Tier ... limit: 20, model: gemini-3.6-flash`. Ese caso no quedo en un archivo de log.
- Lo que hace mi cliente ante un 429 sigue cubierto por pruebas con respuestas simuladas: `test_enviar_peticion_limite_de_uso` (429 se convierte en `TimeoutError`), `test_con_reintento_agota_intentos` y `test_consultar_modelo_convierte_error` (mensaje corto, sin traceback).
- Si necesito repetir el ensayo contra un limite real: `python -m src.ensayo_rate_limit <modelo> <maximo>` con una clave de capa gratuita; cada corrida se agrega a este archivo.
