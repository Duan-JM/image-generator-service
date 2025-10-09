#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API Schemas for Image Generator Service (Pydantic v2 compatible)

This module defines Pydantic models for request/response validation and serialization.
It provides type safety and automatic documentation for the API endpoints.

Author: Duan-JM
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator


class ImageFormat(str, Enum):
    """Supported image formats for output.

    Note: All common image formats are supported for input.
    This enum defines the available output formats.
    """

    PNG = "png"
    JPEG = "jpeg"
    JPG = "jpg"  # Alias for JPEG
    WEBP = "webp"
    BMP = "bmp"
    TIFF = "tiff"
    TIF = "tif"  # Alias for TIFF
    GIF = "gif"


class ImageHostProvider(str, Enum):
    """Supported image hosting providers."""

    IMGUR = "imgur"
    SMMS = "sm.ms"
    AWS_S3 = "aws_s3"
    LOCAL = "local"


class GenerationOptions(BaseModel):
    """
    Options for image generation.

    Attributes:
        width (int): Image width in pixels
        height (int): Image height in pixels
        num_inference_steps (int): Number of denoising steps
        guidance_scale (float): Classifier-free guidance scale
        num_images (int): Number of images to generate
        seed (int): Random seed for reproducible generation
        negative_prompt (str): Negative prompt to avoid certain features
        format (ImageFormat): Output image format
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "width": 512,
                "height": 512,
                "num_inference_steps": 20,
                "guidance_scale": 7.5,
                "num_images": 1,
                "seed": 42,
                "negative_prompt": "blurry, low quality, distorted",
                "format": "png",
            }
        }
    )

    width: int = Field(default=512, description="Image width in pixels", ge=128, le=1024)

    height: int = Field(default=512, description="Image height in pixels", ge=128, le=1024)

    num_inference_steps: int = Field(
        default=20, description="Number of denoising steps", ge=1, le=50
    )

    guidance_scale: float = Field(
        default=7.5, description="Classifier-free guidance scale", ge=1.0, le=20.0
    )

    num_images: int = Field(default=1, description="Number of images to generate", ge=1, le=4)

    seed: Optional[int] = Field(default=None, description="Random seed for reproducible generation")

    negative_prompt: Optional[str] = Field(
        default=None, description="Negative prompt to avoid certain features", max_length=500
    )

    format: ImageFormat = Field(default=ImageFormat.PNG, description="Output image format")

    @field_validator("width", "height")
    @classmethod
    def validate_dimensions(cls, v: int) -> int:
        """Validate image dimensions are multiples of 8."""
        if v % 8 != 0:
            raise ValueError("Image dimensions must be multiples of 8")
        return v


class UploadOptions(BaseModel):
    """
    Options for image upload.

    Attributes:
        auto_upload (bool): Whether to automatically upload to image hosting
        provider (ImageHostProvider): Image hosting provider to use
        public (bool): Whether the image should be publicly accessible
        album_id (str): Album ID for organizing images (provider-specific)
        return_base64 (bool): Whether to return base64 encoded image data in response
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "auto_upload": True,
                "provider": "imgur",
                "public": True,
                "album_id": None,
                "return_base64": False,
            }
        }
    )

    auto_upload: bool = Field(
        default=True, description="Whether to automatically upload to image hosting"
    )

    provider: ImageHostProvider = Field(
        default=ImageHostProvider.IMGUR, description="Image hosting provider to use"
    )

    public: bool = Field(
        default=True, description="Whether the image should be publicly accessible"
    )

    album_id: Optional[str] = Field(
        default=None, description="Album ID for organizing images (provider-specific)"
    )

    return_base64: bool = Field(
        default=False,
        description="Whether to return base64 encoded image data in response (avoids disk storage)",
    )


class ImageGenerationRequest(BaseModel):
    """
    Request model for image generation.

    Attributes:
        prompt (str): Text prompt for image generation
        generation_options (GenerationOptions): Image generation options
        upload_options (UploadOptions): Image upload options
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "prompt": "A beautiful sunset over a mountain landscape, digital art",
                "generation_options": {
                    "width": 512,
                    "height": 512,
                    "num_inference_steps": 20,
                    "guidance_scale": 7.5,
                    "num_images": 1,
                    "seed": 42,
                    "format": "png",
                },
                "upload_options": {"auto_upload": True, "provider": "imgur", "public": True},
            }
        }
    )

    prompt: str = Field(
        description="Text prompt for image generation", min_length=1, max_length=500
    )

    generation_options: GenerationOptions = Field(
        default_factory=GenerationOptions, description="Image generation options"
    )

    upload_options: UploadOptions = Field(
        default_factory=UploadOptions, description="Image upload options"
    )

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, v: str) -> str:
        """Validate prompt content."""
        if not v.strip():
            raise ValueError("Prompt cannot be empty or whitespace only")

        # Basic content filtering
        forbidden_words = ["nsfw", "explicit", "nude", "sexual"]
        lower_prompt = v.lower()
        for word in forbidden_words:
            if word in lower_prompt:
                raise ValueError(f"Prompt contains forbidden content: {word}")

        return v.strip()


class GeneratedImage(BaseModel):
    """
    Information about a generated image.

    Attributes:
        image_id (str): Unique identifier for the image
        url (str): URL where the image can be accessed
        local_path (str): Local file path (if saved locally)
        base64_data (str): Base64 encoded image data (if return_base64 is True)
        width (int): Image width in pixels
        height (int): Image height in pixels
        format (str): Image format
        size_bytes (int): Image size in bytes
        created_at (datetime): Creation timestamp
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "image_id": "img_123456789",
                "url": "https://i.imgur.com/abcd123.png",
                "local_path": "./generated_images/img_123456789.png",
                "base64_data": None,
                "width": 512,
                "height": 512,
                "format": "png",
                "size_bytes": 245760,
                "created_at": "2025-09-29T12:00:00Z",
            }
        }
    )

    image_id: str = Field(description="Unique identifier for the image")

    url: Optional[str] = Field(default=None, description="URL where the image can be accessed")

    local_path: Optional[str] = Field(
        default=None, description="Local file path (if saved locally)"
    )

    base64_data: Optional[str] = Field(
        default=None, description="Base64 encoded image data (data:image/format;base64,...)"
    )

    width: int = Field(description="Image width in pixels")

    height: int = Field(description="Image height in pixels")

    format: str = Field(description="Image format")

    size_bytes: int = Field(description="Image size in bytes")

    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        """Serialize datetime to ISO format string."""
        return value.isoformat() + "Z" if value else None


class ImageGenerationResponse(BaseModel):
    """
    Response model for image generation.

    Attributes:
        request_id (str): Unique request identifier
        prompt (str): Original prompt used
        images (List[GeneratedImage]): List of generated images
        generation_time_seconds (float): Time taken for generation
        model_used (str): Name of the model used
        success (bool): Whether the generation was successful
        message (str): Additional message or error description
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "request_id": "req_123456789",
                "prompt": "A beautiful sunset over a mountain landscape",
                "images": [
                    {
                        "image_id": "img_123456789",
                        "url": "https://i.imgur.com/abcd123.png",
                        "width": 512,
                        "height": 512,
                        "format": "png",
                        "size_bytes": 245760,
                    }
                ],
                "generation_time_seconds": 12.5,
                "model_used": "runwayml/stable-diffusion-v1-5",
                "success": True,
                "message": "Images generated successfully",
            }
        }
    )

    request_id: str = Field(description="Unique request identifier")

    prompt: str = Field(description="Original prompt used")

    images: List[GeneratedImage] = Field(
        default_factory=list, description="List of generated images"
    )

    generation_time_seconds: float = Field(description="Time taken for generation", ge=0.0)

    model_used: str = Field(description="Name of the model used")

    success: bool = Field(description="Whether the generation was successful")

    message: str = Field(description="Additional message or error description")


class HealthResponse(BaseModel):
    """
    Health check response model.

    Attributes:
        status (str): Service status
        version (str): Service version
        uptime_seconds (float): Service uptime in seconds
        model_loaded (bool): Whether the model is loaded
        model_name (str): Name of the loaded model
        device (str): Device being used for inference
        memory_usage (Dict[str, float]): Memory usage information
        timestamp (datetime): Response timestamp
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "uptime_seconds": 3600.0,
                "model_loaded": True,
                "model_name": "runwayml/stable-diffusion-v1-5",
                "device": "cuda",
                "memory_usage": {
                    "gpu_memory_allocated": 2048.5,
                    "gpu_memory_cached": 2304.0,
                    "system_memory_percent": 45.2,
                },
                "timestamp": "2025-09-29T12:00:00Z",
            }
        }
    )

    status: str = Field(description="Service status")
    version: str = Field(description="Service version")
    uptime_seconds: float = Field(description="Service uptime in seconds", ge=0.0)
    model_loaded: bool = Field(description="Whether the model is loaded")
    model_name: str = Field(description="Name of the loaded model")
    device: str = Field(description="Device being used for inference")
    memory_usage: Dict[str, float] = Field(
        default_factory=dict, description="Memory usage information"
    )
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")

    @field_serializer("timestamp")
    def serialize_timestamp(self, value: datetime) -> str:
        """Serialize datetime to ISO format string."""
        return value.isoformat() + "Z" if value else None


class ErrorResponse(BaseModel):
    """
    Error response model.

    Attributes:
        error (str): Error type
        message (str): Error message
        details (Dict[str, Any]): Additional error details
        request_id (str): Request identifier for tracking
        timestamp (datetime): Error timestamp
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "error": "ValidationError",
                "message": "Invalid prompt: prompt cannot be empty",
                "details": {
                    "field": "prompt",
                    "provided_value": "",
                    "expected": "non-empty string",
                },
                "request_id": "req_123456789",
                "timestamp": "2025-09-29T12:00:00Z",
            }
        }
    )

    error: str = Field(description="Error type")
    message: str = Field(description="Error message")
    details: Dict[str, Any] = Field(default_factory=dict, description="Additional error details")
    request_id: Optional[str] = Field(default=None, description="Request identifier for tracking")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")

    @field_serializer("timestamp")
    def serialize_timestamp(self, value: datetime) -> str:
        """Serialize datetime to ISO format string."""
        return value.isoformat() + "Z" if value else None


class ImageEnhancementRequest(BaseModel):
    """
    Request model for image super-resolution enhancement.

    Supports both base64 encoded images and HTTP/HTTPS URLs.

    Attributes:
        images (List[str]): Base64 encoded images or HTTP/HTTPS URLs to enhance
        generation_options (GenerationOptions): Processing options (reused for consistency)
        upload_options (UploadOptions): Image upload options
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "images": [
                    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==",
                    "https://example.com/image.jpg",
                ],
                "generation_options": {"format": "png"},
                "upload_options": {"auto_upload": True, "provider": "imgur", "public": True},
            }
        }
    )

    images: List[str] = Field(
        description="Base64 encoded images (data:image/format;base64,...) or HTTP/HTTPS URLs to enhance",
        min_length=1,
        max_length=100,
    )

    generation_options: GenerationOptions = Field(
        default_factory=GenerationOptions, description="Image processing options"
    )

    upload_options: UploadOptions = Field(
        default_factory=UploadOptions, description="Image upload options"
    )

    @field_validator("images")
    @classmethod
    def validate_images(cls, v: List[str]) -> List[str]:
        """Validate image data (base64 or URLs)."""
        if not v:
            raise ValueError("At least one image must be provided")

        for i, img_data in enumerate(v):
            # Check if it's a URL
            if img_data.startswith(("http://", "https://")):
                # Basic URL validation
                from urllib.parse import urlparse

                try:
                    parsed = urlparse(img_data)
                    if not parsed.netloc:
                        raise ValueError(f"Image {i+1}: Invalid URL format")
                except Exception as e:
                    raise ValueError(f"Image {i+1}: Invalid URL - {str(e)}")

            # Check if it's base64 data
            elif img_data.startswith("data:image/"):
                # Basic validation of base64 format
                try:
                    import base64

                    # Extract base64 data after the comma
                    if "," not in img_data:
                        raise ValueError(f"Image {i+1} missing base64 data")

                    header, data = img_data.split(",", 1)
                    base64.b64decode(data, validate=True)

                except Exception as e:
                    raise ValueError(f"Image {i+1} has invalid base64 data: {str(e)}")

            else:
                raise ValueError(
                    f"Image {i+1} must be either a base64 data URL "
                    f"(data:image/format;base64,...) or HTTP/HTTPS URL"
                )

        return v


class ImageEnhancementResponse(BaseModel):
    """
    Response model for image enhancement.

    Attributes:
        enhanced_images (List[GeneratedImage]): List of enhanced images
        processing_time_ms (float): Total processing time in milliseconds
        model_info (Dict[str, Any]): Information about the model used
        request_id (str): Request identifier
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "enhanced_images": [
                    {
                        "url": "https://i.imgur.com/example.png",
                        "local_path": "/tmp/enhanced_image_001.png",
                        "metadata": {
                            "width": 1024,
                            "height": 1024,
                            "format": "PNG",
                            "size_bytes": 2048576,
                        },
                    }
                ],
                "processing_time_ms": 1500.5,
                "model_info": {"model_name": "caidas/swin2SR-lightweight-x2-64", "device": "cuda"},
                "request_id": "req_12345",
            }
        }
    )

    enhanced_images: List[GeneratedImage] = Field(description="List of enhanced images")

    processing_time_ms: float = Field(description="Total processing time in milliseconds", ge=0)

    model_info: Dict[str, Any] = Field(description="Information about the model used")

    request_id: str = Field(description="Request identifier")


class ModelsListResponse(BaseModel):
    """
    Response model for available models listing.

    Attributes:
        models (List[str]): List of available model names
        current_model (str): Currently loaded model
        total_count (int): Total number of available models
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "models": [
                    "runwayml/stable-diffusion-v1-5",
                    "stabilityai/stable-diffusion-2-1",
                    "runwayml/stable-diffusion-v1-4",
                ],
                "current_model": "runwayml/stable-diffusion-v1-5",
                "total_count": 3,
            }
        }
    )

    models: List[str] = Field(description="List of available model names")

    current_model: str = Field(description="Currently loaded model")

    total_count: int = Field(description="Total number of available models", ge=0)
