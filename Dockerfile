FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# primero las librerias: es lo que menos cambia y asi se reutiliza la capa
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# despues el codigo, copiando solo lo que el servicio usa al ejecutarse
COPY servicio/ servicio/
COPY src/logging_rag.py src/rag_indexer.py src/
COPY corpus/ corpus/

# el indice vive en /app/vectorstore y el registro de consultas en /app/logs; compose monta los dos como volumen
RUN useradd --create-home --uid 10001 app \
    && mkdir -p /app/vectorstore /app/logs \
    && chown app:app /app/vectorstore /app/logs
USER app

EXPOSE 8000

# start-period: al arrancar con clave el servicio indexa el corpus antes de responder
HEALTHCHECK --interval=5s --timeout=3s --start-period=90s --retries=3 \
  CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/salud')"

CMD ["uvicorn", "servicio.main:app", "--host", "0.0.0.0", "--port", "8000"]
