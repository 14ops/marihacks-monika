# Stage 1: Build frontend (if needed for web interface)
FROM node:22-slim AS frontend

WORKDIR /frontend
# Copy frontend files if they exist
COPY monika/frontend/package*.json ./
RUN if [ -f "package.json" ]; then npm ci --ignore-scripts 2>/dev/null || npm install; fi
COPY monika/frontend/ ./
RUN if [ -f "package.json" ]; then npm run build 2>/dev/null || echo "No frontend build needed"; fi

# Stage 2: Build Python package
FROM python:3.12-slim-bookworm AS builder

WORKDIR /app

# Copy Just Monika project files
COPY pyproject.toml README.md ./
COPY monika/ monika/
COPY requirements.txt .

# Install system dependencies for basic functionality
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    make \
    libasound2-dev \
    libportaudio2 \
    && rm -rf /var/lib/apt/lists/*

# Install Just Monika dependencies
RUN pip install --no-cache-dir uv && \
    uv pip install --system -r requirements.txt && \
    uv pip install --system "openai>=1.0" "chromadb" "piper-tts"

# Copy the source code
COPY monika/ /app/monika/

# Stage 3: Runtime
FROM python:3.12-slim-bookworm

# Install runtime system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libasound2 \
    libportaudio2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /usr/local /usr/local
COPY --from=builder /app /app

# Copy continuous demonstration script
COPY run_continuous.py /app/run_continuous.py

# Create non-root user for security
RUN useradd --create-home --shell /bin/bash appuser
USER appuser

# Expose port for API access (optional, for future use)
EXPOSE 8000

# Entry point to run Just Monika continuous demonstration
ENTRYPOINT ["python", "/app/run_continuous.py"]