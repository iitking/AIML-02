# Multi-stage Dockerfile for FastAPI Backend

# ================================
# Stage 1: Build Dependencies
# ================================
FROM python:3.11-slim AS builder

WORKDIR /build

# Install system build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies to wheels
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip wheel --no-cache-dir --no-deps --wheel-dir /build/wheels -r requirements.txt

# ================================
# Stage 2: Runtime Environment (production)
# ================================
FROM python:3.11-slim AS production

WORKDIR /app

# Install runtime system packages (libpq for postgresql, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy pre-built wheels from builder
COPY --from=builder /build/wheels /wheels
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir /wheels/* && \
    rm -rf /wheels

# Create non-root system user for security
RUN groupadd -r meduser && useradd -r -g meduser -d /app meduser

# Create storage directories and set permissions
RUN mkdir -p /app/storage/heatmaps /app/storage/dicom /app/storage/temp && \
    chown -R meduser:meduser /app

# Copy application source code
COPY . /app
RUN chown -R meduser:meduser /app

# Switch to non-root user
USER meduser

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

EXPOSE 8000

# Health check instruction
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
