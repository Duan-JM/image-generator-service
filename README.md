# Image Enhancement Service

🎨 A production-ready AI-powered Image Super-Resolution service that upscales and enhances images using SwinIR/Swin2SR models.

## ✨ Features

- **AI Image Enhancement**: Super-resolution using SwinIR/Swin2SR models (2x, 4x upscaling)
- **Flexible Input**: Support base64-encoded images or direct URLs
- **Flexible Output**: Get enhanced images as base64 data (no disk storage) or upload to cloud
- **Auto Image Hosting**: Upload enhanced images to Imgur, SM.MS, AWS S3, or local storage
- **GPU Acceleration**: CUDA/MPS support with automatic CPU fallback
- **Docker Ready**: Production deployment with docker-compose
- **REST API**: Built with high-performance Sanic framework

## 🚀 Quick Start

### Using Docker (Recommended)

```bash
# Clone and start
git clone https://github.com/your-username/image-enhancement-service.git
cd image-enhancement-service
docker-compose up -d

# Test the service
curl http://localhost:8000/health
```

### Using Poetry

```bash
# Install dependencies
poetry install

# Run the service
poetry run image-generator-service --dev
```

## 📖 Documentation

- **[API Reference](docs/API.md)** - Complete API documentation with examples
- **[Base64 Return Feature](docs/BASE64_FEATURE.md)** - Direct base64 output without disk storage ⭐ NEW
- **[Docker Deployment](docs/DOCKER.md)** - Docker and cross-platform deployment guide
- **[Production Deployment](docs/DEPLOYMENT.md)** - Kubernetes, scaling, and monitoring

## 💡 Basic Usage

### Enhance an Image from URL

```bash
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": ["https://picsum.photos/200/200"],
    "generation_options": {"format": "png"},
    "upload_options": {"auto_upload": true, "provider": "local"}
  }'
```

### Enhance a Base64 Image (Return Base64 - No Disk Storage) ⭐ NEW

```bash
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": ["data:image/png;base64,iVBORw0KGgo..."],
    "generation_options": {"format": "png"},
    "upload_options": {"auto_upload": false, "return_base64": true}
  }'
```

> 💡 **Note**: Setting `return_base64: true` returns the enhanced image directly as base64 data without saving to disk, avoiding disk space waste.

### Check Service Health

```bash
curl http://localhost:8000/health
```

📘 **See [API.md](docs/API.md) for complete API documentation**

## ⚙️ Configuration

Key environment variables (see `docker-compose.yml` for complete list):

```bash
# Model & Device
IMG_ENHANCE_MODEL_NAME=caidas/swin2SR-lightweight-x2-64
IMG_ENHANCE_DEVICE=auto  # auto/cuda/mps/cpu

# Server
IMG_ENHANCE_HOST=0.0.0.0
IMG_ENHANCE_PORT=8000

# Image Hosting
IMG_ENHANCE_IMAGE_HOST_PROVIDER=local  # local/imgur/sm.ms/aws_s3
IMG_ENHANCE_LOCAL_SAVE_PATH=/app/enhanced_images

# Image Hosting API Keys (if using cloud providers)
IMGUR_CLIENT_ID=your_client_id
SMMS_API_KEY=your_api_key
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
```

## 🐳 Docker Deployment

```bash
# Standard deployment
docker-compose up -d

# GPU-enabled deployment
docker-compose -f docker-compose.yml -f docker-compose.gpu.yml up -d

# With Nginx reverse proxy
docker-compose --profile with-nginx up -d
```

📘 **See [DOCKER.md](docs/DOCKER.md) for cross-platform builds, model caching, and advanced deployment**

## 🛠️ Development

```bash
# Install dependencies
poetry install

# Run in dev mode
poetry run image-generator-service --dev

# Run tests
poetry run pytest

# Code formatting
poetry run black src tests
poetry run isort src tests
```

## 🔧 Troubleshooting

**Service won't start:**
- Check if port 8000 is available
- Verify Docker/Poetry installation
- Check logs: `docker-compose logs` or `./logs/service.log`

**Out of memory:**
- Use CPU mode: `IMG_ENHANCE_DEVICE=cpu`
- Reduce batch size: `IMG_ENHANCE_MAX_CONCURRENT=1`

**Model download fails:**
- Check internet connection
- Verify sufficient disk space (5GB+)
- Check Hugging Face is accessible

📘 **See [DEPLOYMENT.md](docs/DEPLOYMENT.md) for production troubleshooting**

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [SwinIR/Swin2SR](https://github.com/JingyunLiang/SwinIR) - Super-resolution models
- [Hugging Face](https://huggingface.co/) - Model hosting and transformers library
- [Sanic](https://sanic.dev/) - High-performance web framework

---

**Happy enhancing! 🎨✨**
