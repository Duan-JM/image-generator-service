#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests for API schemas.
"""

from datetime import datetime

import pytest
from pydantic import ValidationError

from image_generator_service.schemas import (
    ErrorResponse,
    GeneratedImage,
    GenerationOptions,
    HealthResponse,
    ImageEnhancementRequest,
    ImageFormat,
    ImageGenerationRequest,
    ImageGenerationResponse,
    ImageHostProvider,
    ModelsListResponse,
    UploadOptions,
)


class TestSchemas:
    """
    Test cases for API schema validation.
    """

    def test_generation_options_defaults(self):
        """Test GenerationOptions with default values."""
        options = GenerationOptions()

        assert options.width == 512
        assert options.height == 512
        assert options.num_inference_steps == 20
        assert options.guidance_scale == 7.5
        assert options.num_images == 1
        assert options.seed is None
        assert options.negative_prompt is None
        assert options.format == ImageFormat.PNG

    def test_generation_options_validation(self):
        """Test GenerationOptions validation."""
        # Valid options
        options = GenerationOptions(
            width=768,
            height=768,
            num_inference_steps=30,
            guidance_scale=10.0,
            num_images=2,
            seed=12345,
        )

        assert options.width == 768
        assert options.height == 768
        assert options.seed == 12345

    def test_generation_options_dimension_validation(self):
        """Test dimension validation (must be multiples of 8)."""
        with pytest.raises(ValidationError):
            GenerationOptions(width=515)  # Not multiple of 8

        with pytest.raises(ValidationError):
            GenerationOptions(height=515)  # Not multiple of 8

    def test_generation_options_range_validation(self):
        """Test value range validation."""
        # Test minimum values
        with pytest.raises(ValidationError):
            GenerationOptions(width=64)  # Below minimum

        with pytest.raises(ValidationError):
            GenerationOptions(num_inference_steps=0)  # Below minimum

        with pytest.raises(ValidationError):
            GenerationOptions(guidance_scale=0.5)  # Below minimum

        with pytest.raises(ValidationError):
            GenerationOptions(num_images=0)  # Below minimum

        # Test maximum values
        with pytest.raises(ValidationError):
            GenerationOptions(width=2048)  # Above maximum

        with pytest.raises(ValidationError):
            GenerationOptions(num_inference_steps=100)  # Above maximum

        with pytest.raises(ValidationError):
            GenerationOptions(guidance_scale=25.0)  # Above maximum

        with pytest.raises(ValidationError):
            GenerationOptions(num_images=10)  # Above maximum

    def test_upload_options_defaults(self):
        """Test UploadOptions with default values."""
        options = UploadOptions()

        assert options.auto_upload is True
        assert options.provider == ImageHostProvider.IMGUR
        assert options.public is True
        assert options.album_id is None
        assert options.return_base64 is False

    def test_upload_options_return_base64(self):
        """Test UploadOptions with return_base64 option."""
        options = UploadOptions(return_base64=True)

        assert options.return_base64 is True
        assert options.auto_upload is True  # Default

        # Test with both return_base64 and auto_upload=False
        options_both = UploadOptions(return_base64=True, auto_upload=False)
        assert options_both.return_base64 is True
        assert options_both.auto_upload is False

    def test_image_generation_request_validation(self):
        """Test ImageGenerationRequest validation."""
        # Valid request
        request = ImageGenerationRequest(prompt="A beautiful landscape")

        assert request.prompt == "A beautiful landscape"
        assert isinstance(request.generation_options, GenerationOptions)
        assert isinstance(request.upload_options, UploadOptions)

    def test_image_generation_request_prompt_validation(self):
        """Test prompt validation."""
        # Empty prompt
        with pytest.raises(ValidationError):
            ImageGenerationRequest(prompt="")

        # Whitespace-only prompt
        with pytest.raises(ValidationError):
            ImageGenerationRequest(prompt="   ")

        # Forbidden content
        with pytest.raises(ValidationError):
            ImageGenerationRequest(prompt="nsfw content")

    def test_image_generation_request_prompt_length(self):
        """Test prompt length validation."""
        # Too long prompt
        long_prompt = "a" * 501
        with pytest.raises(ValidationError):
            ImageGenerationRequest(prompt=long_prompt)

    def test_generated_image_creation(self):
        """Test GeneratedImage creation."""
        image = GeneratedImage(
            image_id="test_123",
            url="https://example.com/image.png",
            local_path="/path/to/image.png",
            base64_data=None,
            width=512,
            height=512,
            format="png",
            size_bytes=1024,
        )

        assert image.image_id == "test_123"
        assert image.url == "https://example.com/image.png"
        assert image.local_path == "/path/to/image.png"
        assert image.base64_data is None

    def test_generated_image_with_base64(self):
        """Test GeneratedImage creation with base64 data."""
        base64_data = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="

        image = GeneratedImage(
            image_id="test_123",
            url=None,
            local_path=None,
            base64_data=base64_data,
            width=512,
            height=512,
            format="png",
            size_bytes=1024,
        )

        assert image.image_id == "test_123"
        assert image.url is None
        assert image.local_path is None
        assert image.base64_data == base64_data
        assert image.base64_data.startswith("data:image/png;base64,")
        assert image.width == 512
        assert image.height == 512
        assert image.format == "png"
        assert image.size_bytes == 1024
        assert isinstance(image.created_at, datetime)

    def test_image_generation_response_creation(self):
        """Test ImageGenerationResponse creation."""
        response = ImageGenerationResponse(
            request_id="req_123",
            prompt="Test prompt",
            images=[],
            generation_time_seconds=5.5,
            model_used="test-model",
            success=True,
            message="Success",
        )

        assert response.request_id == "req_123"
        assert response.prompt == "Test prompt"
        assert response.images == []
        assert response.generation_time_seconds == 5.5
        assert response.model_used == "test-model"
        assert response.success is True
        assert response.message == "Success"

    def test_health_response_creation(self):
        """Test HealthResponse creation."""
        health = HealthResponse(
            status="healthy",
            version="1.0.0",
            uptime_seconds=3600.0,
            model_loaded=True,
            model_name="test-model",
            device="cuda",
            memory_usage={"gpu": 2048.0},
        )

        assert health.status == "healthy"
        assert health.version == "1.0.0"
        assert health.uptime_seconds == 3600.0
        assert health.model_loaded is True
        assert health.model_name == "test-model"
        assert health.device == "cuda"
        assert health.memory_usage == {"gpu": 2048.0}
        assert isinstance(health.timestamp, datetime)

    def test_error_response_creation(self):
        """Test ErrorResponse creation."""
        error = ErrorResponse(
            error="TestError",
            message="Test error message",
            details={"field": "value"},
            request_id="req_123",
        )

        assert error.error == "TestError"
        assert error.message == "Test error message"
        assert error.details == {"field": "value"}
        assert error.request_id == "req_123"
        assert isinstance(error.timestamp, datetime)

    def test_models_list_response_creation(self):
        """Test ModelsListResponse creation."""
        models_response = ModelsListResponse(
            models=["model1", "model2", "model3"], current_model="model1", total_count=3
        )

        assert models_response.models == ["model1", "model2", "model3"]
        assert models_response.current_model == "model1"
        assert models_response.total_count == 3

    def test_image_format_enum(self):
        """Test ImageFormat enum with all supported formats."""
        assert ImageFormat.PNG == "png"
        assert ImageFormat.JPEG == "jpeg"
        assert ImageFormat.JPG == "jpg"
        assert ImageFormat.WEBP == "webp"
        assert ImageFormat.BMP == "bmp"
        assert ImageFormat.TIFF == "tiff"
        assert ImageFormat.TIF == "tif"
        assert ImageFormat.GIF == "gif"

        # Test that all formats are accessible
        all_formats = [f.value for f in ImageFormat]
        assert len(all_formats) == 8
        assert "png" in all_formats
        assert "jpeg" in all_formats
        assert "jpg" in all_formats
        assert "webp" in all_formats
        assert "bmp" in all_formats
        assert "tiff" in all_formats
        assert "tif" in all_formats
        assert "gif" in all_formats

    def test_image_host_provider_enum(self):
        """Test ImageHostProvider enum."""
        assert ImageHostProvider.IMGUR == "imgur"
        assert ImageHostProvider.SMMS == "sm.ms"
        assert ImageHostProvider.AWS_S3 == "aws_s3"
        assert ImageHostProvider.LOCAL == "local"


class TestImageEnhancementRequest:
    """Test cases for ImageEnhancementRequest schema."""

    def test_valid_base64_images(self):
        """Test ImageEnhancementRequest with valid base64 images."""
        request_data = {
            "images": [
                "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==",
                "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAAA==",
            ]
        }

        request = ImageEnhancementRequest(**request_data)
        assert len(request.images) == 2
        assert all(img.startswith("data:image/") for img in request.images)

    def test_valid_url_images(self):
        """Test ImageEnhancementRequest with valid URL images."""
        request_data = {
            "images": ["https://example.com/image1.jpg", "http://example.com/image2.png"]
        }

        request = ImageEnhancementRequest(**request_data)
        assert len(request.images) == 2
        assert all(img.startswith(("http://", "https://")) for img in request.images)

    def test_mixed_images(self):
        """Test ImageEnhancementRequest with mixed URL and base64 images."""
        request_data = {
            "images": [
                "https://example.com/image.jpg",
                "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==",
            ]
        }

        request = ImageEnhancementRequest(**request_data)
        assert len(request.images) == 2

    def test_invalid_image_format(self):
        """Test ImageEnhancementRequest with invalid image format."""
        request_data = {"images": ["invalid-format"]}

        with pytest.raises(ValidationError) as exc_info:
            ImageEnhancementRequest(**request_data)

        # Check for the core error message in Pydantic v2 format
        error_str = str(exc_info.value)
        assert (
            "must be either a base64 data URL" in error_str
            or "HTTP/HTTPS URL" in error_str
            or "Value error" in error_str
        )

    def test_invalid_url_format(self):
        """Test ImageEnhancementRequest with invalid URL format."""
        request_data = {"images": ["ftp://example.com/image.jpg"]}

        with pytest.raises(ValidationError) as exc_info:
            ImageEnhancementRequest(**request_data)

        # Check for the core error message in Pydantic v2 format
        error_str = str(exc_info.value)
        assert (
            "must be either a base64 data URL" in error_str
            or "HTTP/HTTPS URL" in error_str
            or "Value error" in error_str
        )

    def test_invalid_base64_format(self):
        """Test ImageEnhancementRequest with invalid base64 format."""
        request_data = {"images": ["data:image/png;base64,invalid-base64"]}

        with pytest.raises(ValidationError) as exc_info:
            ImageEnhancementRequest(**request_data)

        assert "invalid base64 data" in str(exc_info.value)

    def test_missing_base64_data(self):
        """Test ImageEnhancementRequest with missing base64 data."""
        request_data = {"images": ["data:image/png;base64"]}

        with pytest.raises(ValidationError) as exc_info:
            ImageEnhancementRequest(**request_data)

        assert "missing base64 data" in str(exc_info.value)

    def test_empty_images_list(self):
        """Test ImageEnhancementRequest with empty images list."""
        request_data = {"images": []}

        with pytest.raises(ValidationError) as exc_info:
            ImageEnhancementRequest(**request_data)

        # Check for list length validation in Pydantic v2 format
        error_str = str(exc_info.value)
        assert (
            "at least 1 item" in error_str
            or "too_short" in error_str
            or "List should have" in error_str
        )

    def test_url_without_hostname(self):
        """Test ImageEnhancementRequest with URL without hostname."""
        request_data = {"images": ["http:///image.jpg"]}

        with pytest.raises(ValidationError) as exc_info:
            ImageEnhancementRequest(**request_data)

        assert "Invalid URL format" in str(exc_info.value)

    def test_default_options(self):
        """Test ImageEnhancementRequest with default options."""
        request_data = {"images": ["https://example.com/image.jpg"]}

        request = ImageEnhancementRequest(**request_data)
        assert isinstance(request.generation_options, GenerationOptions)
        assert isinstance(request.upload_options, UploadOptions)

    def test_custom_options(self):
        """Test ImageEnhancementRequest with custom options."""
        request_data = {
            "images": ["https://example.com/image.jpg"],
            "generation_options": {"format": "jpeg", "width": 1024, "height": 1024},
            "upload_options": {"auto_upload": True, "provider": "imgur", "public": False},
        }

        request = ImageEnhancementRequest(**request_data)
        assert request.generation_options.format == ImageFormat.JPEG
        assert request.generation_options.width == 1024
        assert request.generation_options.height == 1024
        assert request.upload_options.auto_upload is True
        assert request.upload_options.provider == ImageHostProvider.IMGUR
        assert request.upload_options.public is False

    def test_max_images_validation(self):
        """Test ImageEnhancementRequest with maximum number of images."""
        # Test with exactly 100 images (should pass)
        images = [f"https://example.com/image{i}.jpg" for i in range(100)]
        request_data = {"images": images}

        request = ImageEnhancementRequest(**request_data)
        assert len(request.images) == 100

    def test_too_many_images(self):
        """Test ImageEnhancementRequest with too many images."""
        # Test with 101 images (should fail)
        images = [f"https://example.com/image{i}.jpg" for i in range(101)]
        request_data = {"images": images}

        with pytest.raises(ValidationError):
            ImageEnhancementRequest(**request_data)
