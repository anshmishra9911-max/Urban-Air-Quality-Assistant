
FROM python:3.12.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8080 \
    APP_ENV=production

WORKDIR /app

# Install only the system packages needed for Python dependencies.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       gcc \
       libffi-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip==25.3 \
    && pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY tests ./tests
COPY README.md .
COPY pytest.ini .

# Create a dedicated unprivileged application account.
RUN groupadd --system appgroup \
    && useradd --system \
       --gid appgroup \
       --home-dir /app \
       --shell /usr/sbin/nologin \
       appuser \
    && mkdir -p /app/instance \
    && chown -R appuser:appgroup /app

USER appuser

EXPOSE 8080

# Gunicorn binds to the port injected by Cloud Run.
CMD ["sh", "-c", "gunicorn --workers 2 --threads 4 --timeout 30 --bind 0.0.0.0:${PORT:-8080} 'app:create_app()'"]
