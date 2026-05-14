# ─────────────────────────────────────────────────────────────────
# Marvel Characters Pipeline  –  Dockerfile
# ─────────────────────────────────────────────────────────────────
# Imagen base: Python 3.12 slim (Debian Bookworm) para mínimo footprint.
# Arquitectura: linux/amd64 y linux/arm64 (Apple Silicon / AWS Graviton).
# ─────────────────────────────────────────────────────────────────

# ── Etapa 1: builder (instala dependencias en entorno aislado) ──
FROM python:3.12-slim AS builder

WORKDIR /build

# Actualizar pip e instalar dependencias en un virtualenv portable
RUN pip install --upgrade pip --no-cache-dir

COPY requirements.txt .
RUN pip install --no-cache-dir --target=/build/packages -r requirements.txt


# ── Etapa 2: runtime (imagen final ligera) ──────────────────────
FROM python:3.12-slim AS runtime

# Metadatos de imagen
LABEL maintainer="Marvel Pipeline" \
      description="Pipeline híbrido de ingesta y procesamiento de personajes Marvel" \
      version="1.0.0"

# Variables de entorno
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH="/app/src:/build/packages" \
    PIPELINE_INPUT="/app/data/raw/marvel_characters_dataset.csv" \
    PIPELINE_OUTPUT="/app/data/output" \
    PIPELINE_PROCESSED="/app/data/processed"

# Copiar paquetes instalados desde el builder
COPY --from=builder /build/packages /build/packages

# Crear estructura de directorios de trabajo
RUN mkdir -p /app/src \
             /app/data/raw \
             /app/data/processed \
             /app/data/output \
             /app/logs \
             /app/tests

WORKDIR /app

# Copiar código fuente
COPY src/      /app/src/
COPY tests/    /app/tests/

# Copiar dataset inicial (puede sobreescribirse con un volumen)
COPY data/raw/marvel_characters_dataset.csv /app/data/raw/

# Crear usuario no-root para mayor seguridad
RUN useradd -m -u 1001 pipeline && \
    chown -R pipeline:pipeline /app
USER pipeline

# Healthcheck: verifica que el módulo principal sea importable
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
  CMD python -c "import sys; sys.path.insert(0,'/app/src'); from pipeline import run_pipeline; print('OK')"

# Punto de entrada: ejecuta el pipeline completo
CMD ["python", "/app/src/pipeline.py"]
