FROM python:3.9-slim

# Install system dependencies for building Python packages
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN pip install poetry

# Set working directory
WORKDIR /app

# Copy only dependency files first for better caching
COPY pyproject.toml ./

# Configure Poetry and install dependencies (with timeout and network resilience)  
RUN poetry config virtualenvs.create false && \
    poetry install --only=main --no-root --no-cache

# Copy application code
COPY src/ ./src/
COPY docker-entrypoint.sh ./

# Make entrypoint executable and set PYTHONPATH
RUN chmod +x docker-entrypoint.sh
ENV PYTHONPATH=/app/src

# Expose port
EXPOSE 8000

# Set entrypoint
ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["python", "-m", "image_generator_service.cli", "--single-process"]
