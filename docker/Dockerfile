# Multi-stage Dockerfile for Armis Data Pipeline
# Development and Production builds

# Base stage with Python 3.10
FROM python:3.10-slim as base

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PIP_NO_CACHE_DIR=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Set work directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .

# Development stage
FROM base as development

# Install development dependencies
COPY requirements-dev.txt .
RUN pip install -r requirements-dev.txt

# Copy source code
COPY . .

# Create charts directory
RUN mkdir -p charts

# Expose port
EXPOSE 8000

# Development command
CMD ["python", "main.py", "--server", "--host", "0.0.0.0", "--port", "8000"]

# Production stage
FROM base as production

# Install production dependencies only
RUN pip install -r requirements.txt

# Copy source code
COPY src/ ./src/
COPY config.yaml .
COPY main.py .

# Create charts directory
RUN mkdir -p charts

# Create non-root user
RUN useradd --create-home --shell /bin/bash app
RUN chown -R app:app /app
USER app

# Expose port
EXPOSE 8000

# Production command
CMD ["python", "main.py", "--server", "--host", "0.0.0.0", "--port", "8000"] 