### project/Dockerfile
FROM python:3.12-slim

WORKDIR /workspace

# Install system dependencies needed to build psycopg2 if necessary
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Pre-install pipeline application packages
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy current project workspace context
COPY . .

EXPOSE 8501