# Changelog

All notable changes to this project will be documented in this file.

## [1.1.0] - 2025-09-30

### 🎉 Added
- **Base64 Direct Return Feature**: New `return_base64` option in `UploadOptions` that allows returning enhanced images as base64-encoded data directly in the response
  - No disk storage required - images are processed in memory only
  - Perfect for temporary image processing and real-time applications
  - Avoids disk space waste from accumulating temporary files
  - See [BASE64_FEATURE.md](docs/BASE64_FEATURE.md) for detailed usage guide

### 🔧 Changed
- `GeneratedImage` schema now includes optional `base64_data` field
- `UploadOptions` schema now includes `return_base64` boolean field (default: `false`)
- Enhanced `/enhance` endpoint to support three output modes:
  1. **Base64 return** (no disk storage) - when `return_base64=true`
  2. **Cloud upload** (with optional local backup) - when `auto_upload=true`
  3. **Local storage only** - when `provider=local`

### ✅ Testing
- Added comprehensive test coverage for base64 return functionality
- All 139 tests passing successfully
- New tests verify that disk storage is avoided when using `return_base64=true`

### 📝 Documentation
- Added [BASE64_FEATURE.md](docs/BASE64_FEATURE.md) with usage examples in Python, JavaScript, and cURL
- Updated README.md with quick start example for base64 return mode
- Added comparison of different output modes and performance considerations

### 🐛 Fixed
- Enhanced error handling for image processing edge cases
- Improved memory management when processing multiple images

---

## [1.0.0] - 2025-09-29

### 🎉 Initial Release
- AI-powered image super-resolution using SwinIR/Swin2SR models
- Support for base64-encoded images and URL inputs
- Multiple image hosting providers (Imgur, SM.MS, AWS S3, Local)
- GPU acceleration with CUDA/MPS support
- Docker deployment with docker-compose
- REST API built with Sanic framework
- Comprehensive test suite with 95%+ coverage
- Production-ready logging and monitoring
