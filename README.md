# Image Enhancement Service

A production-ready Image Super-Resolution service with automatic image hosting support. Built with SwinIR/Swin2SR models and Sanic web framework.

## Features

✨ **Core Features:**
- 🎨 Image Super-Resolution using SwinIR/Swin2SR models
- 🚀 Fast and scalable web API built with Sanic
- 🌐 Automatic image hosting to multiple providers (Imgur, SM.MS, AWS S3)
- 📈 Comprehensive monitoring and logging
- 🐳 Docker and docker-compose support
- ⚙️ Highly configurable via environment variables
- 📊 Production-ready with health checks and metrics
- 🖼️ Batch image processing support

🌍 **Image Hosting Support:**
- **Imgur**: Popular image hosting with API support
- **SM.MS**: Free image hosting service
- **AWS S3**: Scalable cloud storage
- **Local Storage**: Save images locally with optional backup

🤖 **AI Models:**
- SwinIR Super-Resolution models
- Swin2SR models for different scales (2x, 4x)
- Customizable model loading via Hugging Face transformers
- GPU acceleration support (CUDA/MPS)
- Memory optimization for batch processing

## Quick Start

### Using Docker (Recommended)

1. **Clone the repository:**
```bash
git clone https://github.com/your-username/image-enhancement-service.git
cd image-enhancement-service
```

2. **Start the service:**
```bash
docker-compose up -d
```

3. **Check service health:**
```bash
curl http://localhost:8000/health
```

4. **Enhance your first image:**
```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A beautiful sunset over a mountain landscape, digital art",
    "generation_options": {
      "width": 512,
      "height": 512,
      "num_inference_steps": 20,
      "guidance_scale": 7.5
    },
    "upload_options": {
      "auto_upload": true,
      "provider": "local"
    }
  }'
```

### Manual Installation

1. **Install Python 3.9+**

2. **Install Poetry:**
```bash
curl -sSL https://install.python-poetry.org | python3 -
```

3. **Install basic dependencies:**
```bash
poetry install
```

4. **Install PyTorch (choose one method):**

   **For macOS with Apple Silicon:**
   ```bash
   poetry run pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
   ```
   
   **For macOS with Intel:**
   ```bash
   poetry run pip install torch torchvision
   ```
   
   **For Linux/Windows:**
   ```bash
   poetry install --extras ml
   ```

5. **Run the service:**
```bash
# Using the CLI command
poetry run image-generator-service

# Or using the short alias
poetry run imggen

# With options
poetry run image-generator-service --dev --host 127.0.0.1 --port 8080
```

## API Documentation

### Endpoints

#### Health Check
```http
GET /health
```
Returns service health status, model information, and system metrics.

#### Generate Images
```http
POST /generate
Content-Type: application/json

{
  "prompt": "Your text prompt here",
  "generation_options": {
    "width": 512,
    "height": 512,
    "num_inference_steps": 20,
    "guidance_scale": 7.5,
    "num_images": 1,
    "seed": null,
    "negative_prompt": "blurry, low quality",
    "format": "png"
  },
  "upload_options": {
    "auto_upload": true,
    "provider": "imgur",
    "public": true,
    "album_id": null
  }
}
```

#### List Available Models
```http
GET /models
```
Returns list of available Stable Diffusion models.

#### Service Statistics
```http
GET /stats
```
Returns service usage statistics and performance metrics.

### Response Examples

#### Successful Generation
```json
{
  "request_id": "req_123456789",
  "prompt": "A beautiful sunset over a mountain landscape",
  "images": [
    {
      "image_id": "img_123456789_1",
      "url": "https://i.imgur.com/abcd123.png",
      "local_path": "./generated_images/img_123456789_1.png",
      "width": 512,
      "height": 512,
      "format": "png",
      "size_bytes": 245760,
      "created_at": "2025-09-29T12:00:00Z"
    }
  ],
  "generation_time_seconds": 12.5,
  "model_used": "runwayml/stable-diffusion-v1-5",
  "success": true,
  "message": "Successfully generated 1 image(s)"
}
```

#### Error Response
```json
{
  "error": "ValidationError",
  "message": "Invalid prompt: prompt cannot be empty",
  "details": {
    "field": "prompt",
    "provided_value": ""
  },
  "request_id": "req_123456789",
  "timestamp": "2025-09-29T12:00:00Z"
}
```

## Configuration

The service can be configured via environment variables:

### Server Configuration
- `IMG_GEN_HOST`: Server host (default: `0.0.0.0`)
- `IMG_GEN_PORT`: Server port (default: `8000`)
- `IMG_GEN_WORKERS`: Number of worker processes (default: `1`)
- `IMG_GEN_DEBUG`: Enable debug mode (default: `false`)

### Model Configuration
- `IMG_GEN_MODEL_NAME`: Diffusion model name (default: `runwayml/stable-diffusion-v1-5`)
- `IMG_GEN_DEVICE`: Device for inference (`auto`, `cpu`, `cuda`, `mps`)
- `IMG_GEN_MODEL_CACHE_DIR`: Model cache directory (default: `./models`)
- `IMG_GEN_ENABLE_SAFETY_CHECKER`: Enable NSFW safety checker (default: `true`)

### Image Generation
- `IMG_GEN_DEFAULT_WIDTH`: Default image width (default: `512`)
- `IMG_GEN_DEFAULT_HEIGHT`: Default image height (default: `512`)
- `IMG_GEN_DEFAULT_STEPS`: Default inference steps (default: `20`)
- `IMG_GEN_MAX_WIDTH`: Maximum image width (default: `1024`)
- `IMG_GEN_MAX_HEIGHT`: Maximum image height (default: `1024`)

### Image Hosting
- `IMG_GEN_AUTO_UPLOAD`: Auto-upload images (default: `true`)
- `IMG_GEN_IMAGE_HOST_PROVIDER`: Default provider (`imgur`, `sm.ms`, `aws_s3`, `local`)
- `IMG_GEN_LOCAL_SAVE_PATH`: Local storage path (default: `./generated_images`)

### Image Hosting API Keys
- `IMGUR_CLIENT_ID`: Imgur API client ID
- `SMMS_API_KEY`: SM.MS API key (optional)
- `AWS_ACCESS_KEY_ID`: AWS access key ID
- `AWS_SECRET_ACCESS_KEY`: AWS secret access key
- `AWS_BUCKET_NAME`: S3 bucket name
- `AWS_REGION`: AWS region (default: `us-east-1`)

### Logging
- `IMG_GEN_LOG_LEVEL`: Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`)

## Deployment

### Docker Compose (Production)

1. **Create production configuration:**
```bash
cp docker-compose.yml docker-compose.prod.yml
# Edit docker-compose.prod.yml with your configuration
```

2. **Deploy with Nginx:**
```bash
docker-compose --profile with-nginx up -d
```

3. **Monitor logs:**
```bash
docker-compose logs -f image-generator-service
```

### Kubernetes

Sample Kubernetes manifests are available in the `k8s/` directory:

```bash
kubectl apply -f k8s/
```

### Manual Deployment

1. **Install dependencies:**
```bash
poetry install --only=main
```

2. **Set environment variables:**
```bash
export IMG_GEN_HOST=0.0.0.0
export IMG_GEN_PORT=8000
export IMG_GEN_WORKERS=4
# Add other configuration...
```

3. **Run with production server:**
```bash
poetry run image-generator-service --workers 4
```

## Development

### Setup Development Environment

1. **Clone and setup:**
```bash
git clone https://github.com/your-username/image-generator-service.git
cd image-generator-service
poetry install
```

2. **Run in development mode:**
```bash
poetry run image-generator-service --dev
```

3. **Run tests:**
```bash
poetry run pytest
```

4. **Run with coverage:**
```bash
poetry run pytest --cov=src --cov-report=html
```

5. **Code formatting:**
```bash
poetry run black src tests
poetry run isort src tests
```

6. **Type checking:**
```bash
poetry run mypy src
```

### Adding New Image Hosting Providers

1. **Create provider class:**
```python
from .upload import ImageHostingProvider

class MyProvider(ImageHostingProvider):
    async def upload_image(self, image, filename, options):
        # Implementation here
        return url, metadata
```

2. **Register in ImageUploadManager:**
```python
# In upload.py
if self.config.MY_PROVIDER_API_KEY:
    providers["my_provider"] = MyProvider(
        {"api_key": self.config.MY_PROVIDER_API_KEY},
        self.logger
    )
```

## Performance Optimization

### GPU Acceleration

- **NVIDIA GPU (CUDA):** Automatically detected and used
- **Apple Silicon (MPS):** Supported on macOS with M1/M2 chips
- **CPU Fallback:** Works on any system, slower generation

### Memory Optimization

The service includes several memory optimization features:

- **Attention Slicing:** Reduces VRAM usage
- **xFormers:** Memory-efficient attention (if installed)
- **CPU Offloading:** Moves model components to CPU when not in use
- **VAE Slicing:** Reduces memory for large images

### Model Caching

Models are automatically cached locally to avoid re-downloading:

```bash
# Set custom cache directory
export IMG_GEN_MODEL_CACHE_DIR=/path/to/models
```

## Monitoring and Logging

### Structured Logging

The service provides structured JSON logs for production monitoring:

- **Request logs:** API request/response tracking
- **Generation logs:** Image generation performance
- **Upload logs:** Image hosting operations
- **Error logs:** Detailed error tracking

### Health Checks

```bash
# Basic health check
curl http://localhost:8000/health

# Detailed statistics
curl http://localhost:8000/stats
```

### Metrics Integration

Ready for integration with monitoring systems:
- Prometheus metrics endpoint (optional)
- Custom metrics collection
- Performance tracking

## Troubleshooting

### Common Issues

**Out of Memory Errors:**
- Reduce image dimensions
- Lower number of inference steps
- Enable CPU offloading
- Use attention slicing

**Model Loading Fails:**
- Check internet connection
- Verify model name is correct
- Ensure sufficient disk space
- Check Hugging Face access

**Image Upload Fails:**
- Verify API keys are correct
- Check network connectivity
- Ensure provider limits aren't exceeded

**Slow Generation:**
- Use GPU acceleration
- Install xFormers for memory efficiency
- Reduce image size or steps
- Use faster scheduler

### Debug Mode

```bash
# Enable debug mode
poetry run image-generator-service --debug

# Or via environment
export IMG_GEN_DEBUG=true
poetry run python main.py
```

### Logs Location

- **Application logs:** `./logs/service.log`
- **Request logs:** `./logs/requests.log`
- **Model logs:** `./logs/model.log`
- **Upload logs:** `./logs/upload.log`

## Contributing

1. **Fork the repository**
2. **Create a feature branch:** `git checkout -b feature/amazing-feature`
3. **Make your changes**
4. **Run tests:** `poetry run pytest`
5. **Check code quality:** `poetry run black . && poetry run isort .`
6. **Commit changes:** `git commit -m 'Add amazing feature'`
7. **Push to branch:** `git push origin feature/amazing-feature`
8. **Open a Pull Request**

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [Stability AI](https://stability.ai/) for Stable Diffusion models
- [Hugging Face](https://huggingface.co/) for the Diffusers library
- [Sanic](https://sanic.dev/) for the high-performance web framework
- All the image hosting providers for their APIs

## Support

If you encounter any issues or have questions:

1. Check the [troubleshooting section](#troubleshooting)
2. Search existing [GitHub issues](https://github.com/your-username/image-generator-service/issues)
3. Create a new issue with detailed information
4. Join our community discussions

---

**Happy generating! 🎨✨**
