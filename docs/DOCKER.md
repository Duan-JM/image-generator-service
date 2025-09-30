# Docker Deployment Guide

Complete guide for Docker deployment, cross-platform builds, GPU support, and model caching optimization.

## 🚀 Quick Start

### Basic Deployment

```bash
# Clone repository
git clone https://github.com/your-username/image-enhancement-service.git
cd image-enhancement-service

# Start service (automatic device detection)
docker-compose up -d

# Check status
docker-compose ps
curl http://localhost:8000/health
```

### GPU-Enabled Deployment

```bash
# Start with GPU support (requires nvidia-docker)
docker-compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
```

### With Nginx Reverse Proxy

```bash
# Start with nginx
docker-compose --profile with-nginx up -d
```

## 📦 Dockerfile Variants

All Dockerfiles are located in the `dockerfiles/` directory:

| Dockerfile | Purpose | Build Time | Use Case |
|------------|---------|------------|----------|
| **Dockerfile.main** | Production ready, tested and optimized | ~5 min | **Recommended for production** |
| **Dockerfile.cpu** | CPU-only, no GPU dependencies | ~5 min | CPU-only servers |
| **Dockerfile.nocurl** | Network-minimal, avoids curl timeouts | ~7 min | Restricted network environments |
| **Dockerfile.minimal** | Smallest footprint | Fast | Development/testing |
| **Dockerfile.simple** | Full-featured with extra tools | Slow | Debugging |

### Build Examples

```bash
# Main production build
docker build -f dockerfiles/Dockerfile.main -t image-enhancement-service:main .

# CPU-only build
docker build -f dockerfiles/Dockerfile.cpu -t image-enhancement-service:cpu .

# Using Makefile shortcuts
make build          # Build main version
make build-cpu      # Build CPU version
make build-all      # Build all variants
```

## 🌍 Cross-Platform Deployment (macOS → Linux)

### Scenario: Build on macOS, Deploy to Linux GPU Server

This is a common workflow for developers using macOS who need to deploy to Linux production servers with NVIDIA GPUs.

#### Step 1: Setup Docker Buildx (First Time Only)

```bash
# Enable buildx (if not already enabled)
docker buildx create --use

# Verify platform support
docker buildx ls
```

#### Step 2: Build AMD64 Image on macOS

```bash
# Build for linux/amd64 platform
docker buildx build --platform linux/amd64 \
  -f dockerfiles/Dockerfile.main \
  -t image-enhancement-service:amd64 \
  --load .

# Or use Makefile
make build-amd64
```

#### Step 3: Transfer Image to Linux Server

**Option A: Save and transfer image file**

```bash
# On macOS: Export image
docker save image-enhancement-service:amd64 | gzip > deployment.tar.gz

# Transfer to server
scp deployment.tar.gz user@server:/path/to/deployment/

# On Linux server: Load image
gunzip -c deployment.tar.gz | docker load
```

**Option B: Push to container registry**

```bash
# Tag and push to Docker Hub/registry
docker tag image-enhancement-service:amd64 your-registry/image-enhancement-service:latest
docker push your-registry/image-enhancement-service:latest

# On Linux server: Pull image
docker pull your-registry/image-enhancement-service:latest
```

#### Step 4: Deploy on Linux GPU Server

```bash
# Copy docker-compose files to server
scp docker-compose.yml docker-compose.gpu.yml user@server:/path/to/deployment/

# On Linux server: Start with GPU support
docker-compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
```

## 🎮 GPU Support

### Automatic Device Detection

The service automatically detects and uses the best available compute device:

1. **NVIDIA CUDA** (highest priority) - Linux GPU servers
2. **Apple MPS** (Metal) - macOS with Apple Silicon
3. **CPU** (fallback) - Universal compatibility

Device detection is handled by `docker-entrypoint.sh` at container startup.

### GPU Detection Commands

```bash
# Check local GPU availability
make detect-gpu

# Check Docker GPU support
make detect-docker-gpu

# View device detection logs
docker-compose logs | grep -i "device"
```

### NVIDIA GPU Requirements

**On Linux Host:**

```bash
# Install NVIDIA Docker runtime
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
  sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update
sudo apt-get install -y nvidia-docker2
sudo systemctl restart docker

# Verify GPU access
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi
```

**GPU Configuration in docker-compose.gpu.yml:**

```yaml
services:
  image-enhancement-service:
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

## 💾 Model Caching Optimization

### Why Model Caching Matters

Image enhancement models are large (500MB - 2GB). Without caching:
- ⏱️ **First startup**: 2-5 minutes to download models
- 🔄 **Every container restart**: Re-downloads models
- 💸 **Bandwidth waste**: Repeated downloads

With proper caching:
- ⚡ **First startup**: 2-5 minutes (one-time download)
- 🚀 **Subsequent startups**: 10-30 seconds
- 💚 **Zero re-downloads**: Models persist across restarts

### Model Cache Configuration

**Already configured in docker-compose.yml:**

```yaml
volumes:
  # Primary model cache (Hugging Face models)
  - ./models:/app/models:cached
  
  # Hugging Face cache directory
  - ./cache/huggingface:/home/imggen_user/.cache/huggingface:cached
  
  # Enhanced images storage
  - ./enhanced_images:/app/enhanced_images
```

**Environment variables:**

```yaml
environment:
  # Model cache locations
  - IMG_ENHANCE_MODEL_CACHE_DIR=/app/models
  - HF_HOME=/app/models
  - TRANSFORMERS_CACHE=/app/models
  - HF_HUB_CACHE=/app/models
```

### Pre-download Models (Optional)

```bash
# Create cache directories
mkdir -p models cache/huggingface

# Pre-download models before first deployment
docker run --rm \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/cache/huggingface:/home/imggen_user/.cache/huggingface \
  image-enhancement-service:main \
  python -c "from transformers import AutoModelForImageSegmentation; \
    AutoModelForImageSegmentation.from_pretrained('caidas/swin2SR-lightweight-x2-64', cache_dir='/app/models')"

# Or use make target
make download-model
```

### Verify Model Cache

```bash
# Check cached models
ls -lh ./models/

# Check cache usage
du -sh ./models ./cache

# View cache status
make model-status
```

## 🔧 Common Operations

### Using Makefile Commands

The `Makefile` provides convenient shortcuts:

```bash
# Build operations
make build          # Build standard image
make build-amd64    # Build AMD64 for cross-platform
make build-cpu      # Build CPU-only version
make build-all      # Build all variants

# Service operations
make up             # Start services
make up-gpu         # Start with GPU
make auto-up        # Auto-detect device and start
make up-dev         # Start with logs visible
make down           # Stop services
make restart        # Restart services

# Status and monitoring
make status         # Show service status
make logs           # View real-time logs
make test           # Test service health

# Cleanup
make clean          # Remove containers and images
make clean-cache    # Clear model cache

# GPU operations
make detect-gpu     # Detect local GPU
make detect-docker-gpu  # Detect Docker GPU support

# Model operations
make download-model # Pre-download models
make model-status   # Check model cache

# Help
make help           # Show all available commands
```

### Manual Docker Commands

```bash
# Build image
docker build -t image-enhancement-service .

# Run container
docker run -d \
  --name image-enhancement \
  -p 8000:8000 \
  -v $(pwd)/models:/app/models:cached \
  -e IMG_ENHANCE_DEVICE=auto \
  image-enhancement-service

# Run with GPU
docker run -d \
  --name image-enhancement \
  --gpus all \
  -p 8000:8000 \
  -v $(pwd)/models:/app/models:cached \
  image-enhancement-service

# View logs
docker logs -f image-enhancement

# Stop and remove
docker stop image-enhancement
docker rm image-enhancement
```

## 🐛 Troubleshooting

### Build Issues

**Problem: Network timeout during build**

```bash
# Use nocurl variant
docker build -f dockerfiles/Dockerfile.nocurl -t image-enhancement-service .

# Or disable buildkit cache
docker build --no-cache -t image-enhancement-service .
```

**Problem: Build fails with "no space left on device"**

```bash
# Clean up Docker
docker system prune -a

# Clean up build cache
docker builder prune
```

**Problem: Cross-platform build fails**

```bash
# Recreate buildx builder
docker buildx create --name multiplatform --use
docker buildx inspect --bootstrap
```

### Runtime Issues

**Problem: Service won't start**

```bash
# Check logs
docker-compose logs

# Check if port is in use
lsof -i :8000

# Check Docker daemon
docker info
```

**Problem: GPU not detected**

```bash
# Verify nvidia-docker
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi

# Check GPU config
docker-compose -f docker-compose.yml -f docker-compose.gpu.yml config

# View device detection
docker-compose logs | grep -i "device"
```

**Problem: Models re-downloading every time**

```bash
# Check volume mounts
docker-compose config | grep -A 5 "volumes:"

# Verify cache directories exist
ls -la ./models ./cache

# Check permissions
chmod -R 755 ./models ./cache
```

**Problem: Out of memory**

```bash
# Use CPU mode
docker-compose -e IMG_ENHANCE_DEVICE=cpu up -d

# Reduce memory limits in docker-compose.yml
# Or increase Docker Desktop memory allocation
```

### Performance Issues

**Problem: Slow image enhancement**

```bash
# Verify GPU is being used
docker-compose logs | grep "CUDA\|GPU"

# Check GPU utilization
nvidia-smi

# Try different Dockerfile variant
docker build -f dockerfiles/Dockerfile.cpu -t image-enhancement-service:cpu .
```

**Problem: High memory usage**

```bash
# Reduce concurrent processing
docker-compose exec image-enhancement-service \
  sh -c 'export IMG_ENHANCE_MAX_CONCURRENT=1'

# Or modify docker-compose.yml
environment:
  - IMG_ENHANCE_MAX_CONCURRENT=1
```

## 📊 Production Best Practices

### 1. Use Volume Mounts for Persistence

```yaml
volumes:
  - ./models:/app/models:cached         # Model cache
  - ./enhanced_images:/app/enhanced_images  # Output images
  - ./logs:/app/logs                     # Logs
```

### 2. Set Resource Limits

```yaml
deploy:
  resources:
    limits:
      memory: 4G
      cpus: '2'
    reservations:
      memory: 2G
      cpus: '1'
```

### 3. Health Checks

```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
  interval: 30s
  timeout: 30s
  retries: 3
  start_period: 120s
```

### 4. Use Nginx for Production

```bash
# Start with nginx reverse proxy
docker-compose --profile with-nginx up -d
```

### 5. Monitor Logs

```bash
# Real-time logs
docker-compose logs -f

# Specific service
docker-compose logs -f image-enhancement-service

# With timestamps
docker-compose logs -f --timestamps
```

### 6. Backup Model Cache

```bash
# Backup models directory
tar -czf models-backup.tar.gz ./models

# Restore
tar -xzf models-backup.tar.gz
```

### 7. Use Docker Compose Profiles

```yaml
# Development profile
docker-compose --profile dev up -d

# Production profile
docker-compose --profile prod --profile with-nginx up -d
```

## 🔐 Security Considerations

### 1. Run as Non-Root User

Already configured in Dockerfiles:

```dockerfile
RUN useradd -m -u 1000 imggen_user
USER imggen_user
```

### 2. Limit Network Exposure

```yaml
ports:
  - "127.0.0.1:8000:8000"  # Only localhost access
```

### 3. Use Secrets for API Keys

```yaml
secrets:
  imgur_client_id:
    file: ./secrets/imgur_client_id.txt
```

### 4. Enable Read-Only Root Filesystem

```yaml
security_opt:
  - no-new-privileges:true
read_only: true
tmpfs:
  - /tmp
```

## 📚 Additional Resources

- **Main README**: [../README.md](../README.md) - Quick start guide
- **API Documentation**: [API.md](API.md) - Complete API reference
- **Deployment Guide**: [DEPLOYMENT.md](DEPLOYMENT.md) - Production deployment
- **Docker Compose**: [../docker-compose.yml](../docker-compose.yml) - Standard config
- **GPU Override**: [../docker-compose.gpu.yml](../docker-compose.gpu.yml) - GPU config

## 🆘 Getting Help

If you encounter issues:

1. Check the [Troubleshooting](#troubleshooting) section above
2. Review Docker logs: `docker-compose logs`
3. Verify configuration: `docker-compose config`
4. Check GitHub issues
5. Create a new issue with detailed information

---

**Ready to deploy! 🚀**
