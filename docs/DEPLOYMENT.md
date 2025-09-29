# Deployment Guide

This guide covers various deployment options for the Image Generator Service, from development to production environments.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Docker Deployment](#docker-deployment)
3. [Kubernetes Deployment](#kubernetes-deployment)
4. [Manual Deployment](#manual-deployment)
5. [Production Considerations](#production-considerations)
6. [Monitoring and Logging](#monitoring-and-logging)
7. [Scaling](#scaling)
8. [Troubleshooting](#troubleshooting)

## Prerequisites

### System Requirements

**Minimum Requirements:**
- CPU: 2 cores
- RAM: 4GB
- Storage: 10GB
- OS: Linux, macOS, Windows (with Docker)

**Recommended for Production:**
- CPU: 4+ cores
- RAM: 8GB+ (16GB+ with GPU)
- GPU: NVIDIA GPU with 6GB+ VRAM (optional but recommended)
- Storage: 50GB+ SSD
- OS: Ubuntu 20.04+ or similar Linux distribution

### Software Dependencies

- Docker 20.10+
- Docker Compose 2.0+
- Python 3.8+ (for manual deployment)
- Poetry (for manual deployment)
- Kubernetes 1.20+ (for K8s deployment)

### GPU Support

**NVIDIA GPU (CUDA):**
```bash
# Install NVIDIA Docker runtime
distribution=$(. /etc/os-release;echo $ID$VERSION_ID) \
   && curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add - \
   && curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update
sudo apt-get install -y nvidia-docker2
sudo systemctl restart docker
```

**Verify GPU access:**
```bash
docker run --rm --gpus all nvidia/cuda:11.0-base nvidia-smi
```

## Docker Deployment

### Quick Start

1. **Clone the repository:**
```bash
git clone https://github.com/your-username/image-generator-service.git
cd image-generator-service
```

2. **Start the service:**
```bash
docker-compose up -d
```

3. **Check status:**
```bash
docker-compose ps
docker-compose logs image-generator-service
```

4. **Test the service:**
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
IMG_GEN_MODEL_NAME=runwayml/stable-diffusion-v1-5
IMG_GEN_DEVICE=auto
IMG_GEN_MODEL_CACHE_DIR=/app/models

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
  image-generator-service:
    restart: unless-stopped
    environment:
      - IMG_GEN_WORKERS=4
      - IMG_GEN_DEBUG=false
      - IMG_GEN_LOG_LEVEL=INFO
    deploy:
      resources:
        limits:
          memory: 8G
          cpus: '4'
        reservations:
          memory: 4G
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 120s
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
kubectl create namespace image-generator
```

**2. Create configmap:**
```yaml
# configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: image-generator-config
  namespace: image-generator
data:
  IMG_GEN_HOST: "0.0.0.0"
  IMG_GEN_PORT: "8000"
  IMG_GEN_WORKERS: "2"
  IMG_GEN_MODEL_NAME: "runwayml/stable-diffusion-v1-5"
  IMG_GEN_DEVICE: "auto"
  IMG_GEN_LOG_LEVEL: "INFO"
```

**3. Create secret:**
```yaml
# secret.yaml
apiVersion: v1
kind: Secret
metadata:
  name: image-generator-secrets
  namespace: image-generator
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
  namespace: image-generator
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 20Gi
  storageClassName: fast-ssd
```

**5. Create deployment:**
```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: image-generator-service
  namespace: image-generator
spec:
  replicas: 2
  selector:
    matchLabels:
      app: image-generator-service
  template:
    metadata:
      labels:
        app: image-generator-service
    spec:
      containers:
      - name: image-generator-service
        image: image-generator-service:latest
        ports:
        - containerPort: 8000
        envFrom:
        - configMapRef:
            name: image-generator-config
        - secretRef:
            name: image-generator-secrets
        volumeMounts:
        - name: model-cache
          mountPath: /app/models
        - name: generated-images
          mountPath: /app/generated_images
        resources:
          requests:
            memory: "4Gi"
            cpu: "1"
            nvidia.com/gpu: 1
          limits:
            memory: "8Gi"
            cpu: "4"
            nvidia.com/gpu: 1
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 120
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 60
          periodSeconds: 10
      volumes:
      - name: model-cache
        persistentVolumeClaim:
          claimName: model-cache-pvc
      - name: generated-images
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
  name: image-generator-service
  namespace: image-generator
spec:
  selector:
    app: image-generator-service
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
  name: image-generator-ingress
  namespace: image-generator
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/rate-limit: "10"
    nginx.ingress.kubernetes.io/rate-limit-window: "1m"
spec:
  tls:
  - hosts:
    - your-domain.com
    secretName: image-generator-tls
  rules:
  - host: your-domain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: image-generator-service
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
sudo useradd -r -s /bin/bash -d /opt/image-generator imggen
sudo mkdir -p /opt/image-generator
sudo chown imggen:imggen /opt/image-generator
```

2. **Clone and setup application:**
```bash
sudo -u imggen bash
cd /opt/image-generator
git clone https://github.com/your-username/image-generator-service.git .
poetry install --only=main
```

3. **Create directories:**
```bash
mkdir -p models generated_images logs
```

4. **Create environment file:**
```bash
cat > .env << EOF
IMG_GEN_HOST=0.0.0.0
IMG_GEN_PORT=8000
IMG_GEN_WORKERS=4
IMG_GEN_MODEL_NAME=runwayml/stable-diffusion-v1-5
IMG_GEN_DEVICE=auto
IMG_GEN_LOG_LEVEL=INFO
# Add other configuration...
EOF
```

### Systemd Service

**Create service file:**
```bash
sudo tee /etc/systemd/system/image-generator.service << EOF
[Unit]
Description=Image Generator Service
After=network.target

[Service]
Type=exec
User=imggen
Group=imggen
WorkingDirectory=/opt/image-generator
EnvironmentFile=/opt/image-generator/.env
ExecStart=/opt/image-generator/.venv/bin/python main.py
Restart=always
RestartSec=10
KillMode=mixed
KillSignal=SIGTERM

# Security settings
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ReadWritePaths=/opt/image-generator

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
sudo systemctl enable image-generator
sudo systemctl start image-generator
sudo systemctl status image-generator
```

### Nginx Reverse Proxy

**Install Nginx:**
```bash
sudo apt install nginx
```

**Create site configuration:**
```bash
sudo tee /etc/nginx/sites-available/image-generator << EOF
upstream image_generator {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name your-domain.com;
    
    client_max_body_size 10M;
    
    # Rate limiting
    limit_req_zone \$binary_remote_addr zone=api:10m rate=10r/m;
    
    location /generate {
        limit_req zone=api burst=5 nodelay;
        
        proxy_pass http://image_generator;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        proxy_connect_timeout 30s;
        proxy_send_timeout 300s;
        proxy_read_timeout 300s;
    }
    
    location / {
        proxy_pass http://image_generator;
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
sudo ln -s /etc/nginx/sites-available/image-generator /etc/nginx/sites-enabled/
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
- Enable safety checker in production
- Implement content filtering
- Monitor generated content

4. **Network Security:**
- Use HTTPS/TLS encryption
- Implement rate limiting
- Monitor for abuse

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

generation_counter = Counter('images_generated_total', 'Total generated images')
generation_time = Histogram('image_generation_seconds', 'Time spent generating images')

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
  image-generator-service:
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
upstream image_generator {
    server 10.0.1.10:8000 weight=3;
    server 10.0.1.11:8000 weight=3;
    server 10.0.1.12:8000 weight=2;  # Slower GPU
    
    # Health checks
    keepalive 32;
}
```

**Kubernetes Horizontal Pod Autoscaler:**
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: image-generator-hpa
  namespace: image-generator
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: image-generator-service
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
  image-generator-service:
    deploy:
      resources:
        limits:
          memory: 16G      # Increased
          cpus: '8'        # Increased
        reservations:
          devices:
            - driver: nvidia
              count: 2     # Multiple GPUs
              capabilities: [gpu]
```

## Troubleshooting

### Common Issues

**Out of Memory:**
```bash
# Check GPU memory
nvidia-smi

# Reduce batch size or image dimensions
export IMG_GEN_DEFAULT_WIDTH=256
export IMG_GEN_DEFAULT_HEIGHT=256

# Enable memory optimizations
export IMG_GEN_ENABLE_CPU_OFFLOAD=true
```

**Model Loading Fails:**
```bash
# Check disk space
df -h

# Check internet connectivity
curl -I https://huggingface.co

# Clear cache and retry
rm -rf models/
mkdir models
```

**Service Won't Start:**
```bash
# Check logs
docker-compose logs image-generator-service
# or for systemd
sudo journalctl -u image-generator -f

# Check ports
sudo netstat -tlnp | grep 8000

# Check configuration
python -c "from image_generator_service import Config; print(Config())"
```

### Debug Mode

**Enable Debug Logging:**
```bash
export IMG_GEN_DEBUG=true
export IMG_GEN_LOG_LEVEL=DEBUG
```

**Container Debug:**
```bash
# Access running container
docker exec -it image-generator-service bash

# Check Python environment
python -c "import torch; print(torch.cuda.is_available())"
```

### Performance Issues

**Slow Generation:**
```bash
# Check GPU utilization
nvidia-smi -l 1

# Profile generation
python main.py --profile

# Reduce quality for speed
export IMG_GEN_DEFAULT_STEPS=10
```

**High Memory Usage:**
```bash
# Monitor memory
docker stats image-generator-service

# Enable memory optimizations
export IMG_GEN_ENABLE_ATTENTION_SLICING=true
export IMG_GEN_ENABLE_MEMORY_EFFICIENT_ATTENTION=true
```

This deployment guide covers the most common deployment scenarios. Choose the approach that best fits your infrastructure and requirements.
