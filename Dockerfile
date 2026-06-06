# ===== Build stage =====
FROM python:3.11-slim AS builder

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ===== Runtime stage =====
FROM python:3.11-slim

# Labels for Docker Hub
LABEL maintainer="hmilyld <Hmilyld@gmail.com>"
LABEL description="Document to Markdown converter powered by Microsoft MarkItDown"
LABEL org.opencontainers.image.source="https://github.com/hmilyld/doc2md"
LABEL org.opencontainers.image.title="DOC2MD"
LABEL org.opencontainers.image.description="Free online document to Markdown converter powered by Microsoft MarkItDown"

WORKDIR /app

# Run as non-root
RUN adduser --disabled-password --gecos '' appuser

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application code and fix ownership
COPY app/ ./app/
RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
