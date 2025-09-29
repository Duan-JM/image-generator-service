#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests for custom exceptions.
"""

import pytest

from image_generator_service.utils.exceptions import (
    ImageGeneratorServiceError,
    ValidationError,
    ModelNotLoadedError,
    ModelLoadError,
    ImageGenerationError,
    ImageUploadError,
    ConfigurationError,
    ResourceError,
    SafetyError,
    RateLimitError,
)


class TestExceptions:
    """
    Test cases for custom exception classes.
    """

    def test_base_exception(self):
        """Test base ImageGeneratorServiceError."""
        error = ImageGeneratorServiceError(
            "Test error",
            error_code="TEST_ERROR",
            details={"field": "value"}
        )
        
        assert str(error) == "Test error"
        assert error.message == "Test error"
        assert error.error_code == "TEST_ERROR"
        assert error.details == {"field": "value"}
        
        error_dict = error.to_dict()
        assert error_dict["error"] == "ImageGeneratorServiceError"
        assert error_dict["error_code"] == "TEST_ERROR"
        assert error_dict["message"] == "Test error"
        assert error_dict["details"] == {"field": "value"}

    def test_validation_error(self):
        """Test ValidationError."""
        error = ValidationError(
            "Invalid input",
            field="prompt",
            value=""
        )
        
        assert error.error_code == "VALIDATION_ERROR"
        assert error.details["field"] == "prompt"
        assert error.details["provided_value"] == ""

    def test_model_not_loaded_error(self):
        """Test ModelNotLoadedError."""
        error = ModelNotLoadedError("test-model")
        
        assert "test-model" in str(error)
        assert error.error_code == "MODEL_NOT_LOADED"
        assert error.details["model_name"] == "test-model"

    def test_model_load_error(self):
        """Test ModelLoadError."""
        error = ModelLoadError("test-model", "Out of memory")
        
        assert "test-model" in str(error)
        assert "Out of memory" in str(error)
        assert error.error_code == "MODEL_LOAD_ERROR"
        assert error.details["model_name"] == "test-model"
        assert error.details["reason"] == "Out of memory"

    def test_image_generation_error(self):
        """Test ImageGenerationError."""
        error = ImageGenerationError(
            "Generation failed",
            prompt="test prompt",
            step=5
        )
        
        assert error.error_code == "IMAGE_GENERATION_ERROR"
        assert error.details["prompt"] == "test prompt"
        assert error.details["step"] == 5

    def test_image_upload_error(self):
        """Test ImageUploadError."""
        error = ImageUploadError(
            "Upload failed",
            provider="imgur",
            status_code=400,
            response_data={"error": "Bad request"}
        )
        
        assert error.error_code == "IMAGE_UPLOAD_ERROR"
        assert error.details["provider"] == "imgur"
        assert error.details["status_code"] == 400
        assert error.details["response_data"] == {"error": "Bad request"}

    def test_configuration_error(self):
        """Test ConfigurationError."""
        error = ConfigurationError(
            "Invalid config",
            config_key="API_KEY",
            config_value=""
        )
        
        assert error.error_code == "CONFIGURATION_ERROR"
        assert error.details["config_key"] == "API_KEY"
        assert error.details["config_value"] == ""

    def test_resource_error(self):
        """Test ResourceError."""
        error = ResourceError(
            "Insufficient memory",
            resource_type="gpu_memory",
            available=2.0,
            required=4.0
        )
        
        assert error.error_code == "RESOURCE_ERROR"
        assert error.details["resource_type"] == "gpu_memory"
        assert error.details["available"] == 2.0
        assert error.details["required"] == 4.0

    def test_safety_error(self):
        """Test SafetyError."""
        error = SafetyError(
            "Content flagged",
            prompt="unsafe prompt",
            safety_score=0.9
        )
        
        assert error.error_code == "SAFETY_ERROR"
        assert error.details["prompt"] == "unsafe prompt"
        assert error.details["safety_score"] == 0.9

    def test_rate_limit_error(self):
        """Test RateLimitError."""
        error = RateLimitError(
            "Rate limit exceeded",
            limit=10,
            window_seconds=60,
            retry_after=30
        )
        
        assert error.error_code == "RATE_LIMIT_ERROR"
        assert error.details["limit"] == 10
        assert error.details["window_seconds"] == 60
        assert error.details["retry_after"] == 30
