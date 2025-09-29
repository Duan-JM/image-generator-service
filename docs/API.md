# Image Generator Service API Documentation

This document provides detailed information about the Image Generator Service REST API.

## Base URL

```
http://localhost:8000
```

## Authentication

Currently, the API does not require authentication. In production environments, consider implementing authentication mechanisms such as API keys or JWT tokens.

## Content Type

All API requests and responses use JSON format with `Content-Type: application/json`.

## Rate Limiting

The service includes built-in rate limiting (configurable via Nginx reverse proxy):
- Default: 10 requests per minute per IP
- Burst: 5 additional requests

## API Endpoints

### 1. Service Information

#### GET /

Returns basic service information.

**Response:**
```json
{
  "service": "Image Generator Service",
  "version": "1.0.0",
  "status": "running",
  "docs": "/docs",
  "health": "/health"
}
```

### 2. Health Check

#### GET /health

Returns detailed service health information.

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "uptime_seconds": 3600.0,
  "model_loaded": true,
  "model_name": "runwayml/stable-diffusion-v1-5",
  "device": "cuda",
  "memory_usage": {
    "gpu_memory_allocated": 2048.5,
    "gpu_memory_cached": 2304.0,
    "cpu_memory_percent": 45.2
  },
  "timestamp": "2025-09-29T12:00:00Z"
}
```

**Status Codes:**
- `200 OK`: Service is healthy
- `503 Service Unavailable`: Service is starting or unhealthy

### 3. Generate Images

#### POST /generate

Generates images from a text prompt.

**Request Body:**
```json
{
  "prompt": "A beautiful sunset over a mountain landscape, digital art",
  "generation_options": {
    "width": 512,
    "height": 512,
    "num_inference_steps": 20,
    "guidance_scale": 7.5,
    "num_images": 1,
    "seed": 42,
    "negative_prompt": "blurry, low quality, distorted",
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

**Request Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `prompt` | string | Yes | Text description of the image to generate (1-500 characters) |
| `generation_options` | object | No | Image generation settings |
| `upload_options` | object | No | Image upload settings |

**Generation Options:**

| Parameter | Type | Default | Range | Description |
|-----------|------|---------|-------|-------------|
| `width` | integer | 512 | 128-1024 | Image width (must be multiple of 8) |
| `height` | integer | 512 | 128-1024 | Image height (must be multiple of 8) |
| `num_inference_steps` | integer | 20 | 1-50 | Number of denoising steps |
| `guidance_scale` | float | 7.5 | 1.0-20.0 | Classifier-free guidance scale |
| `num_images` | integer | 1 | 1-4 | Number of images to generate |
| `seed` | integer | null | - | Random seed for reproducible results |
| `negative_prompt` | string | null | 0-500 chars | What to avoid in the image |
| `format` | string | "png" | png/jpeg/webp | Output image format |

**Upload Options:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `auto_upload` | boolean | true | Whether to upload images automatically |
| `provider` | string | "imgur" | Image hosting provider (imgur/sm.ms/aws_s3/local) |
| `public` | boolean | true | Whether images should be publicly accessible |
| `album_id` | string | null | Album ID for organizing images (provider-specific) |

**Success Response (200 OK):**
```json
{
  "request_id": "req_123456789",
  "prompt": "A beautiful sunset over a mountain landscape, digital art",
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

**Error Response (400 Bad Request):**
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

**Status Codes:**
- `200 OK`: Images generated successfully
- `400 Bad Request`: Invalid request parameters
- `429 Too Many Requests`: Rate limit exceeded
- `500 Internal Server Error`: Generation failed
- `503 Service Unavailable`: Model not loaded

### 4. List Available Models

#### GET /models

Returns a list of available Stable Diffusion models.

**Response:**
```json
{
  "models": [
    "runwayml/stable-diffusion-v1-5",
    "stabilityai/stable-diffusion-2-1",
    "runwayml/stable-diffusion-v1-4"
  ],
  "current_model": "runwayml/stable-diffusion-v1-5",
  "total_count": 3
}
```

### 5. Service Statistics

#### GET /stats

Returns service usage statistics and performance metrics.

**Response:**
```json
{
  "uptime_seconds": 7200.0,
  "request_count": 150,
  "generation_count": 200,
  "memory_usage": {
    "gpu_memory_allocated": 2048.5,
    "gpu_memory_cached": 2304.0,
    "cpu_memory_percent": 45.2,
    "cpu_memory_mb": 1024.5
  },
  "model_info": {
    "model_name": "runwayml/stable-diffusion-v1-5",
    "is_loaded": true,
    "device": "cuda",
    "generation_count": 200,
    "load_time": 1698765432.123
  },
  "available_providers": ["imgur", "sm.ms", "local"]
}
```

## Error Handling

All API endpoints return consistent error responses:

```json
{
  "error": "ErrorType",
  "message": "Human-readable error message",
  "details": {
    "key": "additional error context"
  },
  "request_id": "req_123456789",
  "timestamp": "2025-09-29T12:00:00Z"
}
```

### Common Error Types

| Error Type | Description | Status Code |
|------------|-------------|-------------|
| `ValidationError` | Invalid request parameters | 400 |
| `ModelNotLoadedError` | AI model is not available | 503 |
| `SafetyError` | Content flagged by safety checker | 400 |
| `ImageGenerationError` | Image generation failed | 500 |
| `ImageUploadError` | Image upload failed | 500 |
| `ConfigurationError` | Service misconfiguration | 500 |
| `ResourceError` | Insufficient system resources | 500 |
| `RateLimitError` | Rate limit exceeded | 429 |
| `InternalServerError` | Unexpected error | 500 |

## Content Safety

The service includes built-in content safety features:

1. **Prompt Filtering**: Basic keyword filtering for inappropriate content
2. **NSFW Safety Checker**: Uses the built-in Stable Diffusion safety checker
3. **Configurable**: Safety checking can be disabled via configuration

Prompts containing forbidden words will be rejected with a `SafetyError`.

## Rate Limiting

Rate limiting is implemented at the nginx reverse proxy level:

- **Default limit**: 10 requests per minute per IP address
- **Burst allowance**: 5 additional requests
- **Applies to**: `/generate` endpoint primarily
- **Excluded endpoints**: `/health`, `/stats` (no rate limiting)

## Image Hosting Providers

### Imgur
- **Requirements**: `IMGUR_CLIENT_ID` environment variable
- **Features**: Public image hosting, album support
- **Limits**: API rate limits apply

### SM.MS
- **Requirements**: `SMMS_API_KEY` (optional for anonymous uploads)
- **Features**: Free hosting, duplicate detection
- **Limits**: Daily upload limits

### AWS S3
- **Requirements**: AWS credentials and bucket configuration
- **Features**: Scalable, private/public options
- **Costs**: Storage and transfer charges apply

### Local Storage
- **Requirements**: Writable local directory
- **Features**: No external dependencies
- **Considerations**: Requires persistent storage for containers

## Examples

### Basic Image Generation

```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A serene lake at sunset"
  }'
```

### High-Quality Generation

```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A majestic dragon flying over a medieval castle, fantasy art",
    "generation_options": {
      "width": 768,
      "height": 768,
      "num_inference_steps": 30,
      "guidance_scale": 8.0,
      "negative_prompt": "blurry, low quality, watermark"
    }
  }'
```

### Multiple Images with Seed

```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A cute robot in a garden",
    "generation_options": {
      "num_images": 3,
      "seed": 12345
    }
  }'
```

### Local Storage Only

```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A beautiful landscape",
    "upload_options": {
      "auto_upload": true,
      "provider": "local"
    }
  }'
```

### Python Client Example

```python
import requests
import json

def generate_image(prompt, **options):
    """Generate an image using the Image Generator Service."""
    url = "http://localhost:8000/generate"
    
    payload = {
        "prompt": prompt,
        "generation_options": options.get("generation_options", {}),
        "upload_options": options.get("upload_options", {})
    }
    
    response = requests.post(url, json=payload)
    response.raise_for_status()
    
    return response.json()

# Generate image
result = generate_image(
    "A beautiful sunset over mountains",
    generation_options={
        "width": 512,
        "height": 512,
        "num_inference_steps": 25
    }
)

print(f"Generated {len(result['images'])} image(s)")
for image in result['images']:
    print(f"Image URL: {image['url']}")
```

### JavaScript/Node.js Example

```javascript
const axios = require('axios');

async function generateImage(prompt, options = {}) {
  try {
    const response = await axios.post('http://localhost:8000/generate', {
      prompt,
      generation_options: options.generationOptions || {},
      upload_options: options.uploadOptions || {}
    });
    
    return response.data;
  } catch (error) {
    console.error('Generation failed:', error.response?.data || error.message);
    throw error;
  }
}

// Usage
generateImage('A cyberpunk cityscape at night', {
  generationOptions: {
    width: 768,
    height: 512,
    guidance_scale: 8.5
  }
}).then(result => {
  console.log(`Generated ${result.images.length} image(s)`);
  result.images.forEach(image => {
    console.log(`Image URL: ${image.url}`);
  });
});
```

## Webhooks (Future Enhancement)

Planned webhook support for asynchronous processing:

- Webhook URL configuration
- Event types: generation_complete, generation_failed
- Retry logic and authentication

## API Versioning

Currently using implicit v1. Future versions will include:

- URL versioning: `/v1/generate`, `/v2/generate`
- Header versioning: `API-Version: v1`
- Backwards compatibility guarantees

## OpenAPI/Swagger Documentation

Full OpenAPI 3.0 specification available at:

```
http://localhost:8000/docs
```

(Note: This endpoint is planned for future implementation)
