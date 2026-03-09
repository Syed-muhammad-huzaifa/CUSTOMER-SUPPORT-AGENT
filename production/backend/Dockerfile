FROM python:3.11-slim

WORKDIR /app

# System deps needed by asyncpg / cryptography
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source modules
COPY agent/      ./agent/
COPY api/        ./api/
COPY channels/   ./channels/
COPY database/   ./database/
COPY embeddings/ ./embeddings/
COPY kafka/      ./kafka/
COPY workers/    ./workers/

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONPATH=/app

EXPOSE 8000

# Default: run the API server (override CMD in docker-compose for workers)
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
