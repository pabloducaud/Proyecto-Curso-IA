# Diario de fricción del caso modelo

Proyecto seguido: `asistente-ajeno`, una copia de este repositorio con un README de seis líneas que solo decía `docker compose up`.
Fecha: 18-12-2026. Equipo: Windows 11, Python 3.12.10, PowerShell 5.1, Docker Desktop instalado y sin usar.
Cada fila es un momento en que me detuve o tuve que adivinar. Los comandos se ejecutaron de verdad en una carpeta nueva con un entorno virtual nuevo, y las salidas citadas son las que se obtuvieron.

| Nº | Qué pasó | Qué faltaba | Sección |
|----|----------|-------------|---------|
| 1 | La carpeta tiene 54 entradas visibles (57 con las ocultas) y nada dice cuáles importan: scripts de verificación, de demostración, de matrices y el servicio, todo mezclado. | Qué hay en cada carpeta y qué archivos son el servicio. | Estructura |
| 2 | El README solo decía "docker compose up". No dice si hace falta Docker, qué versión de Python usar ni qué puertos deben estar libres. Elegí Python porque era lo que tenía a mano. | Lo que hay que tener antes de empezar. | Requisitos |
| 3 | Con un entorno nuevo, `pip install -r requirements.txt` tardó 5 minutos (17:53 a 17:58) y después `python -m pytest -q` dijo "No module named pytest". | Los pasos de instalación y cuál es el archivo para desarrollo. | Instalación |
| 4 | Instalé pytest a mano y la recolección falló en 3 archivos con "No module named 'langgraph'". Hay dos archivos de requisitos (`requirements.txt` y `requirements-dev.txt`) y nada dice cuál instalar. Con el segundo, 222 pruebas pasaron en 13 segundos. | Qué archivo instalar y para qué sirve cada uno. | Instalación |
| 5 | Sin Docker no supe cómo arrancar. El comando salió de leer la última línea del Dockerfile (`uvicorn servicio.main:app`). | El comando para arrancar sin contenedor. | Cómo arrancar |
| 6 | `/salud` respondió `"estado": "ok"` pero también `"modelo": "sin clave"` y `"motor": "real"`. No supe si era un error ni qué significaba cada campo. | Qué debe verse cuando todo va bien y qué significa cada campo. | Cómo comprobar |
| 7 | La primera consulta respondió 503 con `configuracion_incompleta` (falta GEMINI_API_KEY). Nada decía que existe el motor simulado (`MODO_SIMULADO=1`) ni que `.env.example`, un archivo oculto que solo aparece con `Get-ChildItem -Force`, explica las variables. | Cada variable, si es secreto y su valor por omisión. | Configuración |
| 8 | No supe qué enviar a `/consulta`: usé el campo `question` y respondió 422. Solo el mensaje de error dice que el campo se llama `pregunta`. | Las operaciones del servicio y el cuerpo de cada una. | Descripción |
| 9 | En `/analisis` la fecha más natural, `2026-12-01`, dio 422. El formato dd-mm-aaaa solo aparece en el mensaje de error. | El formato de la fecha y un ejemplo de cuenta. | Descripción |
| 10 | En PowerShell, `curl.exe` con el cuerpo JSON entre comillas simples respondió 422 con "JSON decode error": PowerShell 5.1 quita las comillas dobles del cuerpo. Con una línea de Python sí funcionó. | Un ejemplo que funcione en Windows PowerShell. | Problemas frecuentes |

## Lo que no se pudo reproducir

Intenté simular un puerto ocupado: abrí `python -m http.server 8000` y arranqué uvicorn en el mismo puerto. En este equipo uvicorn arrancó sin error, porque en Windows un programa que escucha en todas las direcciones no impide que otro escuche solo en `127.0.0.1`. Por eso no registré ninguna fricción de puerto ocupado: no la observé. El caso de Docker ("port is already allocated") ya está en los problemas frecuentes del README.

## Lo que muestra el diario

- Diez fricciones en ocho secciones; Instalación y Descripción acumulan dos cada una.
- Ninguna fricción pide una sección nueva: todas caben en las que describe la lección anterior.
- Las dos que más tiempo costaron fueron la 3 y la 4: cinco minutos de instalación para llegar a un error, y otro intento más para dar con el archivo correcto.
