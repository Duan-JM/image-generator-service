#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests for API schemas.
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from image_generator_service.schemas import (
    GenerationOptions,
    UploadOptions,
    ImageGenerationRequest,
    GeneratedImage,
    ImageGenerationResponse,
    HealthResponse,
    ErrorResponse,
    ModelsListResponse,
    ImageFormat,
    ImageHostProvider,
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
            seed=12345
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

    def test_image_generation_request_validation(self):
        """Test ImageGenerationRequest validation."""
        # Valid request
        request = ImageGenerationRequest(
            prompt="A beautiful landscape"
        )
        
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
            width=512,
            height=512,
            format="png",
            size_bytes=1024
        )
        
        assert image.image_id == "test_123"
        assert image.url == "https://example.com/image.png"
        assert image.local_path == "/path/to/image.png"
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
            message="Success"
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
            memory_usage={"gpu": 2048.0}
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
            request_id="req_123"
        )
        
        assert error.error == "TestError"
        assert error.message == "Test error message"
        assert error.details == {"field": "value"}
        assert error.request_id == "req_123"
        assert isinstance(error.timestamp, datetime)

    def test_models_list_response_creation(self):
        """Test ModelsListResponse creation."""
        models_response = ModelsListResponse(
            models=["model1", "model2", "model3"],
            current_model="model1",
            total_count=3
        )
        
        assert models_response.models == ["model1", "model2", "model3"]
        assert models_response.current_model == "model1"
        assert models_response.total_count == 3

    def test_image_format_enum(self):
        """Test ImageFormat enum."""
        assert ImageFormat.PNG == "png"
        assert ImageFormat.JPEG == "jpeg"
        assert ImageFormat.WEBP == "webp"

    def test_image_host_provider_enum(self):
        """Test ImageHostProvider enum."""
        assert ImageHostProvider.IMGUR == "imgur"
        assert ImageHostProvider.SMMS == "sm.ms"
        assert ImageHostProvider.AWS_S3 == "aws_s3"
        assert ImageHostProvider.LOCAL == "local"
