# Verificación cruzada del despliegue
Revisor: Pablo Ducaud (autorrevisión)
Repositorio revisado: Proyecto-Curso-IA (rama main, commit 74ba5e6)
Fecha: 18-12-2026
Se siguió únicamente: README.md

## Resultado por criterio
- VC-1 (clon limpio): PASA - git clone de https://github.com/pabloducaud/Proyecto-Curso-IA.git a una carpeta nueva; trae compose.yaml, ambos Dockerfile, requirements.txt, requirements-dev.txt, .env.example y el corpus, y no trae .env, venv ni vectorstore. Las imágenes se construyeron desde cero, sin archivos del equipo del autor.
- VC-2 (configuración documentada): PASA - .env.example lista GEMINI_API_KEY (vacía) y ENTORNO; el README explica ambas y MODO_SIMULADO. Copy-Item .env.example .env crea el archivo y git check-ignore .env imprime .env, sin cambios pendientes en git.
- VC-3 (arranque con un comando): PASA - docker compose up -d --build terminó con código 0 en 129 s, con las imágenes del proyecto eliminadas antes.
- VC-4 (servicios sanos y alcanzables): PASA - docker compose ps muestra api e interfaz en healthy; /salud responde {"estado":"ok","modelo":"sin clave"}; /docs de la API y la interfaz responden 200 en los puertos 8000 y 8080; sin clave la consulta responde configuracion_incompleta, una pregunta de 1 letra responde entrada_invalida y una inyección responde 400.
- VC-5 (comportamiento verificable): PASA - python -m pytest -q da 109 passed; python -m verificacion.verificar_stack da 7 de 7 comprobaciones cumplidas, con los 14 casos de evaluacion/casos.py contra la API en Docker.
- VC-6 (sin secretos y apagado limpio): PASA - python -m herramientas.buscar_secretos detector-duplicidad/api:0.4 da 5 de 5; docker compose down no deja contenedores ni redes del proyecto.

## Hallazgos
- Hallazgo 1 (VC-3): el README no decía cuánto tarda cada paso la primera vez: la construcción desde cero tomó 129 segundos y la instalación del entorno de Python unos 420 segundos, y quien lo ejecuta por primera vez puede creer que se colgó.
  Decisión: aceptado - se agregaron los tiempos medidos a las secciones Cómo arrancar y Cómo comprobar que funciona del README.
