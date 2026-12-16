# Imagen del backend de TechFix.AI (API FastAPI + patrones LangGraph).
# Las claves (GROQ_API_KEY, AUTH_SECRET...) NO se copian a la imagen: llegan como
# variables de entorno al ejecutar el contenedor. Ver docs/42-docker-entorno-reproducible.md.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
