.PHONY: help build up down logs clean clean-all restart status build-cpu build-minimal build-nocurl build-simple build-all

# Default target
help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Targets:'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-15s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# Docker operations
build: ## Build the Docker image
	docker-compose build --no-cache

build-cache: ## Build the Docker image with cache
	docker-compose build

build-amd64: ## Build AMD64 image for deployment (macOS -> Linux server)
	docker buildx build --platform linux/amd64 -t image-enhancement-service:amd64 --load .

build-multi: ## Build multi-platform image (AMD64 + ARM64)
	docker buildx build --platform linux/amd64,linux/arm64 -t image-enhancement-service:multi .

# Dockerfile variant builds
build-cpu: ## Build CPU-only optimized image
	docker build -f dockerfiles/Dockerfile.cpu -t image-enhancement-service:cpu .

build-minimal: ## Build minimal image for testing
	docker build -f dockerfiles/Dockerfile.minimal -t image-enhancement-service:minimal .

build-nocurl: ## Build without curl (for network-restricted environments)
	docker build -f dockerfiles/Dockerfile.nocurl -t image-enhancement-service:nocurl .

build-simple: ## Build simple version with system tools
	docker build -f dockerfiles/Dockerfile.simple -t image-enhancement-service:simple .

build-all: ## Build all Dockerfile variants
	@echo "Building all Dockerfile variants..."
	$(MAKE) build
	$(MAKE) build-cpu
	$(MAKE) build-minimal
	$(MAKE) build-nocurl
	@echo "All variants built successfully!"

up: ## Start the service
	docker-compose up -d
	@echo "Service started. Check status with: make status"

up-dev: ## Start the service in development mode (with logs)
	docker-compose up

up-gpu: ## Start the service with GPU support
	docker-compose -f docker-compose.yml -f docker-compose.gpu.yml up -d

down: ## Stop the service
	docker-compose down

restart: ## Restart the service
	docker-compose restart

status: ## Show service status
	docker-compose ps
	@echo ""
	@echo "Service logs (last 20 lines):"
	@docker-compose logs --tail=20 image-enhancement-service

logs: ## Show service logs
	docker-compose logs -f image-enhancement-service

logs-all: ## Show all services logs
	docker-compose logs -f

# Maintenance operations
clean: ## Clean up stopped containers and unused images
	docker-compose down --remove-orphans
	docker image prune -f

clean-all: ## Clean up everything (including volumes - CAREFUL!)
	@echo "WARNING: This will delete all data including model cache!"
	@read -p "Are you sure? [y/N]: " confirm; \
	if [ "$$confirm" = "y" ] || [ "$$confirm" = "Y" ]; then \
		docker-compose down -v --remove-orphans; \
		docker image prune -af; \
		docker volume prune -f; \
	else \
		echo "Aborted."; \
	fi

# GPU/CPU Detection
detect-gpu: ## Detect if GPU is available
	@echo "Checking GPU availability..."
	@if command -v nvidia-smi >/dev/null 2>&1; then \
		echo "✅ NVIDIA GPU detected:"; \
		nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; \
	else \
		echo "❌ No NVIDIA GPU detected, will use CPU mode"; \
	fi

detect-docker-gpu: ## Check if Docker can access GPU
	@echo "Checking Docker GPU support..."
	@if docker run --rm --gpus all nvidia/cuda:11.8-base-ubuntu20.04 nvidia-smi 2>/dev/null; then \
		echo "✅ Docker GPU support is working"; \
	else \
		echo "❌ Docker GPU support not available"; \
	fi

# Model operations
download-model: ## Pre-download the model
	docker-compose run --rm image-enhancement-service \
		huggingface-cli download caidas/swin2SR-lightweight-x2-64

model-status: ## Check model cache status
	@echo "Model cache directory contents:"
	@ls -la ./models/ 2>/dev/null || echo "Models directory not found"
	@echo ""
	@echo "Huggingface cache directory contents:"
	@ls -la ./cache/huggingface/ 2>/dev/null || echo "Huggingface cache directory not found"

# Setup operations
setup: ## Initial setup - create directories and download model
	mkdir -p models enhanced_images logs cache/huggingface
	@echo "Directories created. Building image..."
	$(MAKE) build-cache
	@echo "Downloading model..."
	$(MAKE) download-model
	@echo "Setup complete! Start the service with: make up"

setup-amd64: ## Setup for AMD64 deployment
	mkdir -p models enhanced_images logs cache/huggingface
	@echo "Building AMD64 image for deployment..."
	$(MAKE) build-amd64
	@echo "AMD64 image built. Use: docker save image-enhancement-service:amd64 | gzip > image-enhancement-amd64.tar.gz"

# Development operations
dev: ## Start development environment
	mkdir -p models enhanced_images logs cache/huggingface
	$(MAKE) build-cache
	$(MAKE) up-dev

dev-gpu: ## Start development environment with GPU
	mkdir -p models enhanced_images logs cache/huggingface
	$(MAKE) build-cache
	$(MAKE) up-gpu

test: ## Run a test request
	@echo "Testing image enhancement service..."
	@sleep 5  # Wait for service to be ready
	curl -X POST http://localhost:8000/health || echo "Service not ready"

# Auto deployment based on GPU availability
auto-up: ## Automatically start with GPU if available, otherwise CPU
	@$(MAKE) detect-gpu
	@if command -v nvidia-smi >/dev/null 2>&1; then \
		echo "Starting with GPU support..."; \
		$(MAKE) up-gpu; \
	else \
		echo "Starting with CPU only..."; \
		$(MAKE) up; \
	fi

# Nginx operations
nginx-up: ## Start with Nginx reverse proxy
	docker-compose --profile with-nginx up -d

nginx-logs: ## Show Nginx logs
	docker-compose logs -f nginx

# Redis operations  
redis-up: ## Start with Redis
	docker-compose --profile with-redis up -d

# Full stack
full-up: ## Start with all services (Nginx + Redis)
	docker-compose --profile with-nginx --profile with-redis up -d

full-logs: ## Show all services logs
	docker-compose --profile with-nginx --profile with-redis logs -f