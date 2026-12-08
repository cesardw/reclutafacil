FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Usuario sin privilegios; /app/instance guarda la base de datos y los CV.
RUN useradd --uid 1000 --create-home appuser \
 && mkdir -p /app/instance && chown -R appuser /app/instance
USER appuser
EXPOSE 5000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/salud')" || exit 1
# 1 worker con hilos: así las métricas de Prometheus se mantienen coherentes.
CMD ["sh", "-c", "python -m flask --app app init-db && exec gunicorn --bind 0.0.0.0:5000 --workers 1 --threads 4 app:app"]