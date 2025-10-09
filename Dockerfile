FROM python:3.9-slim

# 自动检测 apt 源格式
RUN set -eux; \
    if [ -f /etc/apt/sources.list ]; then \
        sed -i 's|deb.debian.org|mirrors.aliyun.com|g' /etc/apt/sources.list || true; \
        sed -i 's|security.debian.org|mirrors.aliyun.com|g' /etc/apt/sources.list || true; \
    elif [ -f /etc/apt/sources.list.d/debian.sources ]; then \
        sed -i 's|http://deb.debian.org/debian|http://mirrors.aliyun.com/debian|g' /etc/apt/sources.list.d/debian.sources || true; \
        sed -i 's|http://security.debian.org/debian-security|http://mirrors.aliyun.com/debian-security|g' /etc/apt/sources.list.d/debian.sources || true; \
    fi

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

RUN poetry config virtualenvs.create false && \
    poetry config repositories.tuna https://pypi.tuna.tsinghua.edu.cn/simple && \
    poetry config installer.parallel true && \
    poetry config cache-dir '/tmp/poetry-cache' && \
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
CMD ["python", "-m", "image_generator_service.cli"]
