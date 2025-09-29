FROM python:3.9-slim

# Configure pip to use Alibaba Cloud mirror for faster downloads in China
RUN pip config set global.index-url https://mirrors.aliyun.com/pypi/simple \
    && pip config set global.trusted-host mirrors.aliyun.com

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    wget \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry with pip mirror
RUN pip install poetry

# Set working directory
WORKDIR /app

# Copy Poetry files and install dependencies
COPY pyproject.toml poetry.lock* ./
RUN poetry config virtualenvs.create false \
    && poetry config repositories.aliyun https://mirrors.aliyun.com/pypi/simple \
    && poetry source add --priority=primary aliyun https://mirrors.aliyun.com/pypi/simple \
    && poetry lock --no-update \
    && poetry install --only=main --no-root

# Copy application code
COPY src/ ./src/
COPY main.py ./
COPY models/ ./models/

# Create directories and user
RUN mkdir -p /app/logs /app/models /app/generated_images /home/imggen_user/.cache/huggingface \
    && groupadd -r imggen_user \
    && useradd -r -g imggen_user -d /home/imggen_user imggen_user \
    && chown -R imggen_user:imggen_user /app /home/imggen_user

# Set environment variables for Hugging Face cache
ENV HF_HOME=/app/models
ENV TRANSFORMERS_CACHE=/app/models
ENV HF_HUB_CACHE=/app/models

# Set Python path
ENV PYTHONPATH=/app/src:$PYTHONPATH

# Switch to non-root user
USER imggen_user

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=120s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Run the application
CMD ["python", "main.py"]
