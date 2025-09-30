# Image Enhancement Service API Documentation

This document provides detailed information about the Image Enhancement Service REST API.

## Overview

The Image Enhancement Service provides AI-powered image super-resolution capabilities using SwinIR/Swin2SR models. The service can enhance images provided as base64 data or downloaded from URLs, automatically upscaling them with improved quality.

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

## Image Input Support

The service supports multiple image input formats for maximum flexibility:

### Input Methods

#### 1. Base64 Encoded Images
```json
{
  "images": ["data:image/png;base64,iVBORw0KGgo..."]
}
```
- Format: `data:image/{format};base64,{data}`
- Best for: Small images, embedded data, browser uploads
- No external dependencies

#### 2. HTTP/HTTPS URLs
```json
{
  "images": ["https://example.com/image.jpg"]
}
```
- Direct links to publicly accessible images
- Automatic download and processing
- Supports redirects (up to 10 redirects)
- Best for: Remote images, CDN hosted images

#### 3. Mixed Input
```json
{
  "images": [
    "https://example.com/image1.jpg",
    "data:image/png;base64,iVBORw0KGgo..."
  ]
}
```
- Combine URLs and base64 in single request
- Process multiple images from different sources

### Supported Image Formats
- **PNG** - Lossless compression, transparency support
- **JPEG/JPG** - Lossy compression, smaller file size
- **WebP** - Modern format, good compression
- **BMP** - Uncompressed bitmap
- **TIFF** - High quality, large files
- **GIF** - Animated images (first frame only)

### URL Requirements & Limits

| Constraint | Default Value | Description |
|------------|---------------|-------------|
| **Protocols** | HTTP, HTTPS | Only these protocols are supported |
| **Max File Size** | 10MB | Configurable via `IMG_ENHANCE_MAX_IMAGE_SIZE` |
| **Download Timeout** | 30 seconds | Configurable via `IMG_ENHANCE_DOWNLOAD_TIMEOUT` |
| **Max Redirects** | 10 | Automatic redirect following |
| **Authentication** | None | URLs must be publicly accessible |

### URL Error Codes

When URL download fails, the following error codes are returned:

| Error Code | Description |
|------------|-------------|
| `HTTP_ERROR` | HTTP status code not 200 (e.g., 404, 403) |
| `UNSUPPORTED_CONTENT_TYPE` | Image format not supported |
| `FILE_TOO_LARGE` | Image exceeds size limit |
| `NETWORK_ERROR` | Connection failed or timeout |
| `DOWNLOAD_TIMEOUT` | Download exceeded timeout limit |
| `INVALID_URL_SCHEME` | URL protocol not HTTP/HTTPS |
| `INVALID_URL_HOSTNAME` | Invalid or unreachable hostname |

### Configuration

Control URL download behavior via environment variables:

```bash
# Enable/disable URL downloads
IMG_ENHANCE_ALLOW_URL_DOWNLOAD=true

# Domain whitelist (comma-separated, empty = all allowed)
IMG_ENHANCE_URL_WHITELIST=example.com,cdn.example.com

# Redirect handling
IMG_ENHANCE_FOLLOW_REDIRECTS=true
IMG_ENHANCE_MAX_REDIRECTS=10

# Size and timeout limits
IMG_ENHANCE_MAX_IMAGE_SIZE=10485760  # 10MB in bytes
IMG_ENHANCE_DOWNLOAD_TIMEOUT=30      # seconds
```

## API Endpoints

### 1. Service Information

#### GET /

Returns basic service information.

**Response:**
```json
{
**Response:**
```json
{
  "service": "Image Enhancement Service",
  "version": "1.0.0",
  "status": "running",
  "docs": "/docs",
  "health": "/health"
}
```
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
  "model_name": "caidas/swin2SR-lightweight-x2-64",
  "device": "cuda",
  "memory_usage": {
    "gpu_memory_allocated": 1024.5,
    "gpu_memory_cached": 1280.0,
    "cpu_memory_percent": 35.2
  },
  "timestamp": "2025-09-30T12:00:00Z"
}
```

**Status Codes:**
- `200 OK`: Service is healthy
- `503 Service Unavailable`: Service is starting or unhealthy

### 3. Enhance Images

#### POST /enhance

Enhances images using AI super-resolution models.

**Request Body:**
```json
{
  "images": [
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==",
    "https://example.com/image.jpg"
  ],
  "generation_options": {
    "format": "png"
  },
  "upload_options": {
    "auto_upload": true,
    "provider": "imgur",
    "public": true
  }
}
```

**Request Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `images` | array | Yes | Array of images to enhance (base64 data URLs or HTTP/HTTPS URLs) |
| `generation_options` | object | No | Image processing settings |
| `upload_options` | object | No | Image upload settings |

**Image Input Formats:**

| Format | Example | Description |
|--------|---------|-------------|
| Base64 | `data:image/png;base64,{data}` | Base64 encoded image with MIME type |
| HTTP URL | `https://example.com/image.jpg` | Direct link to image file |
| HTTPS URL | `https://example.com/image.png` | Secure direct link to image file |

**Generation Options:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `format` | string | "png" | Output image format (png/jpeg/webp) |

**Upload Options:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `auto_upload` | boolean | true | Whether to upload enhanced images automatically |
| `provider` | string | "imgur" | Image hosting provider (imgur/sm.ms/aws_s3/local) |
| `public` | boolean | true | Whether images should be publicly accessible |

**Success Response (200 OK):**
```json
{
  "request_id": "req_123456789",
  "images": [
    {
      "image_id": "img_123456789_1",
      "url": "https://i.imgur.com/abcd123.png",
      "local_path": "./generated_images/img_123456789_1.png",
      "width": 512,
      "height": 512,
      "format": "png",
      "size_bytes": 245760,
      "created_at": "2025-09-30T12:00:00Z"
    }
  ],
  "generation_time_seconds": 8.5,
  "model_used": "caidas/swin2SR-lightweight-x2-64",
  "success": true,
  "message": "Successfully enhanced 1 image(s)"
}
```

**Error Response (400 Bad Request):**
```json
{
  "error": "ValidationError",
  "message": "Invalid image data: Image 1 must be either a base64 data URL or HTTP/HTTPS URL",
  "details": {
    "field": "images",
    "image_index": 0,
    "provided_value": "invalid_data"
  },
  "request_id": "req_123456789",
  "timestamp": "2025-09-30T12:00:00Z"
}
```

**Error Response (URL Download Failed):**
```json
{
  "error": "URLDownloadError",
  "message": "Failed to download image from URL",
  "details": {
    "url": "https://example.com/nonexistent.jpg",
    "status_code": 404,
    "error_code": "HTTP_ERROR"
  },
  "request_id": "req_123456789",
  "timestamp": "2025-09-30T12:00:00Z"
}
```

**Status Codes:**
- `200 OK`: Images enhanced successfully
- `400 Bad Request`: Invalid request parameters or image data
- `429 Too Many Requests`: Rate limit exceeded
- `500 Internal Server Error`: Enhancement failed
- `503 Service Unavailable`: Model not loaded

### 4. List Available Models

#### GET /models

Returns a list of available super-resolution models.

**Response:**
```json
{
  "models": [
    "caidas/swin2SR-lightweight-x2-64",
    "caidas/swin2SR-realworld-sr-x4-64-bsrgan-psnr",
    "caidas/swin2SR-classical-sr-x2-64"
  ],
  "current_model": "caidas/swin2SR-lightweight-x2-64",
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
  "enhancement_count": 200,
  "memory_usage": {
    "gpu_memory_allocated": 1024.5,
    "gpu_memory_cached": 1280.0,
    "cpu_memory_percent": 35.2,
    "cpu_memory_mb": 512.5
  },
  "model_info": {
    "model_name": "caidas/swin2SR-lightweight-x2-64",
    "is_loaded": true,
    "device": "cuda",
    "enhancement_count": 200,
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
| `ValidationError` | Invalid request parameters or image data | 400 |
| `URLDownloadError` | Failed to download image from URL | 400 |
| `ModelNotLoadedError` | AI model is not available | 503 |
| `SafetyError` | Content flagged by safety checker | 400 |
| `ImageGenerationError` | Image enhancement failed | 500 |
| `ImageUploadError` | Image upload failed | 500 |
| `ConfigurationError` | Service misconfiguration | 500 |
| `ResourceError` | Insufficient system resources | 500 |
| `RateLimitError` | Rate limit exceeded | 429 |
| `InternalServerError` | Unexpected error | 500 |

## Content Safety

The service includes built-in content safety features:

1. **URL Validation**: Strict validation of image URLs to prevent security issues
2. **File Type Checking**: Only allows supported image formats
3. **Size Limits**: Configurable limits on download size and image dimensions
4. **Timeout Protection**: Prevents hanging on slow or unresponsive URLs
5. **Redirect Limits**: Maximum number of redirects to prevent infinite loops

URLs that fail validation or point to inappropriate content will be rejected with appropriate error messages.

## Rate Limiting

Rate limiting is implemented at the nginx reverse proxy level:

- **Default limit**: 10 requests per minute per IP address
- **Burst allowance**: 5 additional requests
- **Applies to**: `/enhance` endpoint primarily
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

## Usage Examples

### Quick Test with curl

#### 1. Basic URL Enhancement
```bash
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": ["https://picsum.photos/200/200"],
    "generation_options": {"format": "png"},
    "upload_options": {"auto_upload": true, "provider": "local"}
  }'
```

#### 2. Base64 Image Enhancement
```bash
# First, convert your image to base64
IMAGE_BASE64=$(base64 -i your_image.png)

# Then enhance it
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d "{
    \"images\": [\"data:image/png;base64,$IMAGE_BASE64\"],
    \"generation_options\": {\"format\": \"png\"},
    \"upload_options\": {\"auto_upload\": true, \"provider\": \"local\"}
  }"
```

#### 3. Multiple Images (Batch Processing)
```bash
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": [
      "https://picsum.photos/100/100?random=1",
      "https://picsum.photos/100/100?random=2",
      "https://via.placeholder.com/150x150.png"
    ],
    "generation_options": {"format": "png"}
  }'
```

#### 4. Mixed Input (URL + Base64)
```bash
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": [
      "https://picsum.photos/64/64",
      "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="
    ],
    "generation_options": {"format": "jpeg"}
  }'
```

#### 5. Using Different Image Hosting Providers

**Local Storage:**
```bash
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": ["https://example.com/image.jpg"],
    "upload_options": {
      "auto_upload": true,
      "provider": "local"
    }
  }'
```

**Imgur:**
```bash
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": ["https://example.com/image.jpg"],
    "upload_options": {
      "auto_upload": true,
      "provider": "imgur",
      "public": true
    }
  }'
```

**AWS S3:**
```bash
curl -X POST http://localhost:8000/enhance \
  -H "Content-Type: application/json" \
  -d '{
    "images": ["https://example.com/image.jpg"],
    "upload_options": {
      "auto_upload": true,
      "provider": "aws_s3",
      "public": false
    }
  }'
```

### Recommended Test URLs

These are reliable public image sources for testing:

```bash
# Lorem Picsum - High-quality random images
https://picsum.photos/200/200
https://picsum.photos/300/300?random=1

# Via Placeholder - Simple placeholder images
https://via.placeholder.com/150x150.png
https://via.placeholder.com/200x200.jpg

# HTTPBin - Test image endpoints
https://httpbin.org/image/png
https://httpbin.org/image/jpeg
```

### Python Client Example

```python
import requests
import base64
from io import BytesIO

def enhance_image_from_url(url, **options):
    """Enhance an image from URL using the Image Enhancement Service."""
    api_url = "http://localhost:8000/enhance"
    
    payload = {
        "images": [url],
        "generation_options": options.get("generation_options", {}),
        "upload_options": options.get("upload_options", {})
    }
    
    response = requests.post(api_url, json=payload)
    response.raise_for_status()
    
    return response.json()

def enhance_image_from_file(file_path, **options):
    """Enhance an image from local file."""
    # Read and encode image
    with open(file_path, 'rb') as f:
        img_data = base64.b64encode(f.read()).decode('utf-8')
    
    # Determine MIME type based on file extension
    if file_path.lower().endswith(('.png',)):
        mime_type = 'image/png'
    elif file_path.lower().endswith(('.jpg', '.jpeg')):
        mime_type = 'image/jpeg'
    else:
        mime_type = 'image/png'  # default
    
    data_url = f"data:{mime_type};base64,{img_data}"
    
    payload = {
        "images": [data_url],
        "generation_options": options.get("generation_options", {}),
        "upload_options": options.get("upload_options", {})
    }
    
    response = requests.post("http://localhost:8000/enhance", json=payload)
    response.raise_for_status()
    
    return response.json()

# Usage examples
# Enhance from URL
result = enhance_image_from_url("https://picsum.photos/300/300")
print(f"Enhanced {len(result['images'])} image(s)")
for image in result['images']:
    print(f"Enhanced image URL: {image['url']}")

# Enhance from local file
result = enhance_image_from_file("./my_image.jpg", 
    generation_options={"format": "png"},
    upload_options={"provider": "local"}
)
```

### JavaScript/Node.js Example

```javascript
const axios = require('axios');
const fs = require('fs');

async function enhanceImageFromUrl(imageUrl, options = {}) {
  try {
    const response = await axios.post('http://localhost:8000/enhance', {
      images: [imageUrl],
      generation_options: options.generationOptions || {},
      upload_options: options.uploadOptions || {}
    });
    
    return response.data;
  } catch (error) {
    console.error('Enhancement failed:', error.response?.data || error.message);
    throw error;
  }
}

async function enhanceImageFromFile(filePath, options = {}) {
  try {
    // Read and encode file
    const fileBuffer = fs.readFileSync(filePath);
    const base64Data = fileBuffer.toString('base64');
    
    // Determine MIME type
    const ext = filePath.toLowerCase().split('.').pop();
    const mimeType = ext === 'png' ? 'image/png' : 
                     ext === 'jpg' || ext === 'jpeg' ? 'image/jpeg' : 
                     'image/png';
    
    const dataUrl = `data:${mimeType};base64,${base64Data}`;
    
    const response = await axios.post('http://localhost:8000/enhance', {
      images: [dataUrl],
      generation_options: options.generationOptions || {},
      upload_options: options.uploadOptions || {}
    });
    
    return response.data;
  } catch (error) {
    console.error('Enhancement failed:', error.response?.data || error.message);
    throw error;
  }
}

// Usage
enhanceImageFromUrl('https://picsum.photos/400/400', {
  generationOptions: { format: 'png' },
  uploadOptions: { provider: 'imgur' }
}).then(result => {
  console.log(`Enhanced ${result.images.length} image(s)`);
  result.images.forEach(image => {
    console.log(`Enhanced image URL: ${image.url}`);
  });
});
```

## Webhooks (Future Enhancement)

Planned webhook support for asynchronous processing:

- Webhook URL configuration
- Event types: enhancement_complete, enhancement_failed
- Retry logic and authentication

## API Versioning

Currently using implicit v1. Future versions will include:

- URL versioning: `/v1/enhance`, `/v2/enhance`
- Header versioning: `API-Version: v1`
- Backwards compatibility guarantees

## OpenAPI/Swagger Documentation

Full OpenAPI 3.0 specification available at:

```
http://localhost:8000/docs
```

(Note: This endpoint is planned for future implementation)
