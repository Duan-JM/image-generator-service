# Production Deployment Guide

Comprehensive guide for deploying the Image Enhancement Service to production environments, including Kubernetes, monitoring, scaling, and security best practices.

> **📘 For Docker deployment**, see [DOCKER.md](DOCKER.md) for complete Docker setup, cross-platform builds, GPU support, and model caching.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Kubernetes Deployment](#kubernetes-deployment)
3. [Manual Deployment](#manual-deployment)
4. [Production Considerations](#production-considerations)
5. [Monitoring and Logging](#monitoring-and-logging)
6. [Scaling](#scaling)
7. [Security](#security)
8. [Troubleshooting](#troubleshooting)

## Prerequisites

### System Requirements

**Minimum Requirements:**
- CPU: 2 cores
- RAM: 2GB
- Storage: 5GB
- OS: Linux, macOS, Windows

**Recommended for Production:**
- CPU: 4+ cores
- RAM: 4GB+ (8GB+ with GPU)
- GPU: NVIDIA GPU with 4GB+ VRAM (optional but strongly recommended)
- Storage: 20GB+ SSD
- OS: Ubuntu 20.04+ or equivalent

### Software Requirements

- **For Docker**: Docker 20.10+, Docker Compose 2.0+ (see [DOCKER.md](DOCKER.md))
- **For Kubernetes**: Kubernetes 1.20+, kubectl, Helm 3.0+
- **For Manual**: Python 3.9+, Poetry 1.2+
## Quick Start (Docker)

For quick Docker deployment, see **[DOCKER.md](DOCKER.md)** which includes:
- Basic deployment commands
- GPU support setup
- Cross-platform builds (macOS → Linux)
- Model caching configuration
- Troubleshooting
```

**Verify GPU access:**
```bash
docker run --rm --gpus all nvidia/cuda:11.0-base nvidia-smi
```

## Docker Deployment

### Quick Start

The service provides multiple Dockerfile variants in the `dockerfiles/` directory for different deployment scenarios. See `dockerfiles/README.md` for detailed information.

1. **Clone the repository:**
```bash
git clone https://github.com/Duan-JM/image-generator-service.git
cd image-generator-service
```

2. **Start the service (using default Dockerfile):**
```bash
docker-compose up -d
```

3. **Or build with specific Dockerfile variant:**
```bash
# CPU-only version (no GPU dependencies)
make build-cpu

# AMD64 for cross-platform deployment 
make build-amd64

# Build all variants
make build-all
```

4. **Check status:**
```bash
docker-compose ps
docker-compose logs image-enhancement-service
```

5. **Test the service:**
```bash
curl http://localhost:8000/health
```

### Configuration

**Environment Variables:**
Create a `.env` file:

```bash
# Server Configuration
IMG_GEN_HOST=0.0.0.0
IMG_GEN_PORT=8000
IMG_GEN_WORKERS=1
IMG_GEN_DEBUG=false

# Model Configuration
IMG_GEN_MODEL_NAME=caidas/swin2SR-lightweight-x2-64
IMG_GEN_DEVICE=auto
IMG_GEN_MODEL_CACHE_DIR=/app/models

# Image Processing Settings
IMG_GEN_DEFAULT_WIDTH=256
IMG_GEN_DEFAULT_HEIGHT=256
IMG_GEN_MAX_WIDTH=1024
IMG_GEN_MAX_HEIGHT=1024
IMG_GEN_MAX_BATCH_SIZE=4
IMG_GEN_REQUEST_TIMEOUT=120

# Image Hosting
IMG_GEN_AUTO_UPLOAD=true
IMG_GEN_IMAGE_HOST_PROVIDER=imgur

# API Keys
IMGUR_CLIENT_ID=your_imgur_client_id
SMMS_API_KEY=your_smms_api_key

# AWS S3 (if using)
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_BUCKET_NAME=your_bucket_name
AWS_REGION=us-east-1

# URL Download Settings
IMG_GEN_MAX_IMAGE_SIZE_MB=10
IMG_GEN_DOWNLOAD_TIMEOUT=30

# Logging
IMG_GEN_LOG_LEVEL=INFO
```

**Docker Compose Override:**
Create `docker-compose.override.yml` for local customizations:

```yaml
version: '3.8'

services:
  image-generator-service:
    environment:
      - IMG_GEN_DEBUG=true
      - IMG_GEN_LOG_LEVEL=DEBUG
    volumes:
      - ./dev_models:/app/models
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

### Production Docker Deployment

1. **Create production configuration:**
```bash
cp docker-compose.yml docker-compose.prod.yml
```

2. **Edit for production:**
```yaml
version: '3.8'

services:
  image-enhancement-service:
    restart: unless-stopped
    environment:
      - IMG_GEN_WORKERS=2
      - IMG_GEN_DEBUG=false
      - IMG_GEN_LOG_LEVEL=INFO
    deploy:
      resources:
        limits:
          memory: 4G
          cpus: '2'
        reservations:
          memory: 2G
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 60s
```

3. **Deploy with Nginx:**
```bash
docker-compose -f docker-compose.prod.yml --profile with-nginx up -d
```

### SSL/TLS Setup

**Using Let's Encrypt with Nginx:**

1. **Install Certbot:**
```bash
sudo apt-get install certbot python3-certbot-nginx
```

2. **Obtain certificate:**
```bash
sudo certbot --nginx -d your-domain.com
```

3. **Update nginx configuration:**
```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.com;
    
    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
    
    # Rest of configuration...
}
```

## Kubernetes Deployment

### Basic Deployment

**1. Create namespace:**
```bash
kubectl create namespace image-enhancement
```

**2. Create configmap:**
```yaml
# configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: image-enhancement-config
  namespace: image-enhancement
data:
  IMG_GEN_HOST: "0.0.0.0"
  IMG_GEN_PORT: "8000"
  IMG_GEN_WORKERS: "2"
  IMG_GEN_MODEL_NAME: "caidas/swin2SR-lightweight-x2-64"
  IMG_GEN_DEVICE: "auto"
  IMG_GEN_LOG_LEVEL: "INFO"
  IMG_GEN_MAX_BATCH_SIZE: "4"
  IMG_GEN_REQUEST_TIMEOUT: "120"
```

**3. Create secret:**
```yaml
# secret.yaml
apiVersion: v1
kind: Secret
metadata:
  name: image-enhancement-secrets
  namespace: image-enhancement
type: Opaque
stringData:
  IMGUR_CLIENT_ID: "your_imgur_client_id"
  AWS_ACCESS_KEY_ID: "your_access_key"
  AWS_SECRET_ACCESS_KEY: "your_secret_key"
```

**4. Create persistent volume claim:**
```yaml
# pvc.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: model-cache-pvc
  namespace: image-enhancement
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 10Gi
  storageClassName: fast-ssd
```

**5. Create deployment:**
```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: image-enhancement-service
  namespace: image-enhancement
spec:
  replicas: 2
  selector:
    matchLabels:
      app: image-enhancement-service
  template:
    metadata:
      labels:
        app: image-enhancement-service
    spec:
      containers:
      - name: image-enhancement-service
        image: image-enhancement-service:latest
        ports:
        - containerPort: 8000
        envFrom:
        - configMapRef:
            name: image-enhancement-config
        - secretRef:
            name: image-enhancement-secrets
        volumeMounts:
        - name: model-cache
          mountPath: /app/models
        - name: enhanced-images
          mountPath: /app/enhanced_images
        resources:
          requests:
            memory: "2Gi"
            cpu: "0.5"
            nvidia.com/gpu: 1
          limits:
            memory: "4Gi"
            cpu: "2"
            nvidia.com/gpu: 1
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 60
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
      volumes:
      - name: model-cache
        persistentVolumeClaim:
          claimName: model-cache-pvc
      - name: enhanced-images
        emptyDir: {}
      nodeSelector:
        accelerator: nvidia-tesla-k80  # Adjust for your GPU nodes
```

**6. Create service:**
```yaml
# service.yaml
apiVersion: v1
kind: Service
metadata:
  name: image-enhancement-service
  namespace: image-enhancement
spec:
  selector:
    app: image-enhancement-service
  ports:
    - protocol: TCP
      port: 80
      targetPort: 8000
  type: ClusterIP
```

**7. Create ingress:**
```yaml
# ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: image-enhancement-ingress
  namespace: image-enhancement
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/rate-limit: "10"
    nginx.ingress.kubernetes.io/rate-limit-window: "1m"
    nginx.ingress.kubernetes.io/proxy-body-size: "10m"
spec:
  tls:
  - hosts:
    - your-domain.com
    secretName: image-enhancement-tls
  rules:
  - host: your-domain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: image-enhancement-service
            port:
              number: 80
```

**8. Deploy to Kubernetes:**
```bash
kubectl apply -f configmap.yaml
kubectl apply -f secret.yaml
kubectl apply -f pvc.yaml
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
kubectl apply -f ingress.yaml
```

### GPU Node Setup

**Install NVIDIA Device Plugin:**
```bash
kubectl apply -f https://raw.githubusercontent.com/NVIDIA/k8s-device-plugin/v0.14.0/nvidia-device-plugin.yml
```

**Verify GPU nodes:**
```bash
kubectl describe nodes
# Look for nvidia.com/gpu in Allocatable resources
```

## Manual Deployment

### System Preparation

1. **Update system:**
```bash
sudo apt update && sudo apt upgrade -y
```

2. **Install Python 3.8+:**
```bash
sudo apt install python3.9 python3.9-venv python3-pip
```

3. **Install Poetry:**
```bash
curl -sSL https://install.python-poetry.org | python3 -
export PATH="$HOME/.local/bin:$PATH"
```

### Application Setup

1. **Create application user:**
```bash
sudo useradd -r -s /bin/bash -d /opt/image-enhancement imgenhance
sudo mkdir -p /opt/image-enhancement
sudo chown imgenhance:imgenhance /opt/image-enhancement
```

2. **Clone and setup application:**
```bash
sudo -u imgenhance bash
cd /opt/image-enhancement
git clone https://github.com/Duan-JM/image-generator-service.git .
poetry install --only=main
```

3. **Create directories:**
```bash
mkdir -p models enhanced_images logs
```

4. **Create environment file:**
```bash
cat > .env << EOF
IMG_GEN_HOST=0.0.0.0
IMG_GEN_PORT=8000
IMG_GEN_WORKERS=2
IMG_GEN_MODEL_NAME=caidas/swin2SR-lightweight-x2-64
IMG_GEN_DEVICE=auto
IMG_GEN_LOG_LEVEL=INFO
# Add other configuration...
EOF
```

### Systemd Service

**Create service file:**
```bash
sudo tee /etc/systemd/system/image-enhancement.service << EOF
[Unit]
Description=Image Enhancement Service
After=network.target

[Service]
Type=exec
User=imgenhance
Group=imgenhance
WorkingDirectory=/opt/image-enhancement
EnvironmentFile=/opt/image-enhancement/.env
ExecStart=/opt/image-enhancement/.venv/bin/python main.py
Restart=always
RestartSec=10
KillMode=mixed
KillSignal=SIGTERM

# Security settings
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ReadWritePaths=/opt/image-enhancement

# Resource limits
LimitNOFILE=65536
LimitNPROC=4096

[Install]
WantedBy=multi-user.target
EOF
```

**Enable and start service:**
```bash
sudo systemctl daemon-reload
sudo systemctl enable image-enhancement
sudo systemctl start image-enhancement
sudo systemctl status image-enhancement
```

### Nginx Reverse Proxy

**Install Nginx:**
```bash
sudo apt install nginx
```

**Create site configuration:**
```bash
sudo tee /etc/nginx/sites-available/image-enhancement << EOF
upstream image_enhancement {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name your-domain.com;
    
    client_max_body_size 10M;
    
    # Rate limiting
    limit_req_zone \$binary_remote_addr zone=api:10m rate=10r/m;
    
    location /enhance {
        limit_req zone=api burst=5 nodelay;
        
        proxy_pass http://image_enhancement;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        proxy_connect_timeout 30s;
        proxy_send_timeout 120s;
        proxy_read_timeout 120s;
    }
    
    location / {
        proxy_pass http://image_enhancement;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF
```

**Enable site:**
```bash
sudo ln -s /etc/nginx/sites-available/image-enhancement /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## Production Considerations

### Security

1. **Firewall Configuration:**
```bash
# UFW example
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

2. **API Authentication (Custom Implementation):**
```python
# Add to your middleware
@app.middleware("request")
async def authenticate_request(request):
    api_key = request.headers.get("X-API-Key")
    if not api_key or not validate_api_key(api_key):
        return json({"error": "Unauthorized"}, status=401)
```

3. **Content Security:**
- Validate URL inputs to prevent SSRF attacks
- Implement file type and size restrictions
- Monitor image downloads and processing
- Block access to private IP ranges and localhost

4. **URL Download Security:**
- Restrict allowed domains (optional whitelist)
- Set timeout limits for downloads
- Limit maximum file sizes
- Prevent infinite redirects
- Validate SSL certificates for HTTPS URLs

5. **Network Security:**
- Use HTTPS/TLS encryption
- Implement rate limiting
- Monitor for abuse
- Consider network isolation for URL downloads

### Performance Optimization

1. **Model Optimization:**
```bash
# Enable optimizations
export IMG_GEN_DEVICE=cuda
export CUDA_VISIBLE_DEVICES=0
# Install xFormers for memory efficiency
pip install xformers
```

2. **Resource Management:**
```yaml
# Docker resource limits
deploy:
  resources:
    limits:
      memory: 8G
      cpus: '4'
    reservations:
      devices:
        - driver: nvidia
          count: 1
          capabilities: [gpu]
```

3. **Caching Strategy:**
- Persistent model cache
- Image result caching (optional)
- CDN for served images

### Backup and Recovery

1. **Configuration Backup:**
```bash
# Backup configuration
tar -czf config-backup-$(date +%Y%m%d).tar.gz \
  .env docker-compose.yml nginx.conf
```

2. **Model Cache Backup:**
```bash
# Backup models (large files)
rsync -av --progress models/ backup-server:/backup/models/
```

3. **Generated Images:**
```bash
# Backup generated images if stored locally
rsync -av --progress generated_images/ backup-server:/backup/images/
```

## Monitoring and Logging

### Application Monitoring

**Prometheus Metrics (Future Enhancement):**
```python
# Add to your application
from prometheus_client import Counter, Histogram, generate_latest

enhancement_counter = Counter('images_enhanced_total', 'Total enhanced images')
enhancement_time = Histogram('image_enhancement_seconds', 'Time spent enhancing images')
url_download_counter = Counter('url_downloads_total', 'Total URL downloads', ['status'])

@app.route('/metrics')
def metrics():
    return generate_latest()
```

**Health Check Monitoring:**
```bash
#!/bin/bash
# health-check.sh
response=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health)
if [ $response -ne 200 ]; then
    echo "Service unhealthy: HTTP $response"
    # Alert or restart logic
fi
```

### Log Management

**Centralized Logging (ELK Stack):**
```yaml
# docker-compose.logging.yml
version: '3.8'
services:
  image-enhancement-service:
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "5"
    # Or use log shipping
    depends_on:
      - filebeat
      
  filebeat:
    image: docker.elastic.co/beats/filebeat:7.15.0
    volumes:
      - ./filebeat.yml:/usr/share/filebeat/filebeat.yml:ro
      - /var/lib/docker/containers:/var/lib/docker/containers:ro
      - /var/run/docker.sock:/var/run/docker.sock:ro
```

**Log Rotation:**
```bash
# /etc/logrotate.d/image-generator
/opt/image-generator/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    notifempty
    create 0644 imggen imggen
    postrotate
        systemctl reload image-generator
    endscript
}
```

## Scaling

### Horizontal Scaling

**Load Balancer Configuration:**
```nginx
upstream image_enhancement {
    server 10.0.1.10:8000 weight=3;
    server 10.0.1.11:8000 weight=3;
    server 10.0.1.12:8000 weight=2;  # Lower spec hardware
    
    # Health checks
    keepalive 32;
}
```

**Kubernetes Horizontal Pod Autoscaler:**
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: image-enhancement-hpa
  namespace: image-enhancement
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: image-enhancement-service
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

### Vertical Scaling

**Resource Adjustment:**
```yaml
services:
  image-enhancement-service:
    deploy:
      resources:
        limits:
          memory: 8G       # Enhanced for multiple concurrent requests
          cpus: '4'        # Increased for better URL download performance
        reservations:
          devices:
            - driver: nvidia
              count: 1     # GPU for SwinIR acceleration (optional)
              capabilities: [gpu]
```

## Troubleshooting

### Common Issues

**Out of Memory:**
```bash
# Check available memory
free -h

# Reduce concurrent processing
export IMG_ENHANCE_MAX_CONCURRENT=1

# Monitor memory usage
top -p $(pgrep -f image_enhancement)

# Enable memory optimizations
export IMG_ENHANCE_ENABLE_CPU_OFFLOAD=true
```

**Model Loading Fails:**
```bash
# Check disk space
df -h

# Check internet connectivity for model downloads
curl -I https://huggingface.co

# Clear cache and retry
rm -rf models/
mkdir models

# Manual model download
huggingface-cli download caidas/swin2SR-lightweight-x2-64
```

**URL Download Issues:**
```bash
# Test URL accessibility
curl -I "https://picsum.photos/400/300"

# Check redirect handling
curl -L -I "https://picsum.photos/400/300"

# Debug download in service
export IMG_ENHANCE_DEBUG_DOWNLOADS=true
```

**Service Won't Start:**
```bash
# Check logs
docker-compose logs image-enhancement-service
# or for systemd
sudo journalctl -u image-enhancement -f

# Check ports
sudo netstat -tlnp | grep 8000

# Test configuration
python -c "from image_generator_service import Config; print(Config())"
```

### Debug Mode

**Enable Debug Logging:**
```bash
export IMG_ENHANCE_DEBUG=true
export IMG_ENHANCE_LOG_LEVEL=DEBUG
```

**Container Debug:**
```bash
# Access running container
docker exec -it image-enhancement-service bash

# Check Python environment
python -c "import PIL; print(PIL.__version__)"

# Test model loading
python -c "from image_generator_service.model import ImageEnhancementModel; model = ImageEnhancementModel()"
```

### Performance Issues

**Slow Enhancement:**
```bash
# Check CPU utilization
htop

# Profile enhancement requests
python -m cProfile -o profile.stats main.py

# Monitor processing time
tail -f logs/requests.log | grep "processing_time"
```

**URL Download Timeouts:**
```bash
# Check network latency
ping google.com

# Increase download timeout
export IMG_ENHANCE_DOWNLOAD_TIMEOUT=60

# Test problematic URLs manually
curl -v --max-time 30 "https://example.com/image.jpg"
```

**High Memory Usage:**
```bash
# Monitor memory
docker stats image-enhancement-service

# Enable garbage collection
export IMG_ENHANCE_ENABLE_GC=true

# Limit image sizes
export IMG_ENHANCE_MAX_IMAGE_SIZE=10485760  # 10MB
```

This deployment guide covers the most common deployment scenarios. Choose the approach that best fits your infrastructure and requirements.
