#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Custom Exceptions for Image Generator Service

This module defines custom exception classes for the image generator service,
providing specific error types for better error handling and debugging.

Author: Duan-JM
"""

from typing import Any, Dict, Optional


class ImageGeneratorServiceError(Exception):
    """
    Base exception class for Image Generator Service.

    This is the base class for all custom exceptions in the service.
    It provides a consistent interface for error handling.

    Attributes:
        message (str): Error message
        error_code (str): Specific error code
        details (Dict[str, Any]): Additional error details
    """

    def __init__(
        self,
        message: str,
        error_code: str = "GENERAL_ERROR",
        details: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize the exception.

        Args:
            message (str): Error message
            error_code (str): Specific error code
            details (Optional[Dict[str, Any]]): Additional error details
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert exception to dictionary format.

        Returns:
            Dict[str, Any]: Exception details as dictionary
        """
        return {
            "error": self.__class__.__name__,
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
        }


class ValidationError(ImageGeneratorServiceError):
    """
    Raised when input validation fails.

    This exception is raised when request data fails validation,
    such as invalid prompts, parameters, or configuration.
    """

    def __init__(self, message: str, field: Optional[str] = None, value: Any = None):
        """
        Initialize validation error.

        Args:
            message (str): Error message
            field (Optional[str]): Field that failed validation
            value (Any): Value that caused the error
        """
        details = {}
        if field:
            details["field"] = field
        if value is not None:
            details["provided_value"] = str(value)

        super().__init__(message, "VALIDATION_ERROR", details)


class ModelError(ImageGeneratorServiceError):
    """
    Base class for model-related errors.
    """

    pass


class ModelNotLoadedError(ModelError):
    """
    Raised when attempting to use a model that hasn't been loaded.
    """

    def __init__(self, model_name: Optional[str] = None):
        """
        Initialize model not loaded error.

        Args:
            model_name (Optional[str]): Name of the model that wasn't loaded
        """
        message = "Model is not loaded"
        details = {}

        if model_name:
            message = f"Model '{model_name}' is not loaded"
            details["model_name"] = model_name

        super().__init__(message, "MODEL_NOT_LOADED", details)


class ModelLoadError(ModelError):
    """
    Raised when model loading fails.
    """

    def __init__(self, model_name: str, reason: Optional[str] = None):
        """
        Initialize model load error.

        Args:
            model_name (str): Name of the model that failed to load
            reason (Optional[str]): Reason for the failure
        """
        message = f"Failed to load model '{model_name}'"
        details = {"model_name": model_name}

        if reason:
            message += f": {reason}"
            details["reason"] = reason

        super().__init__(message, "MODEL_LOAD_ERROR", details)


class ImageGenerationError(ImageGeneratorServiceError):
    """
    Raised when image generation fails.
    """

    def __init__(self, message: str, prompt: Optional[str] = None, step: Optional[int] = None):
        """
        Initialize image generation error.

        Args:
            message (str): Error message
            prompt (Optional[str]): Prompt that caused the error
            step (Optional[int]): Generation step where error occurred
        """
        details = {}

        if prompt:
            details["prompt"] = prompt
        if step is not None:
            details["step"] = step

        super().__init__(message, "IMAGE_GENERATION_ERROR", details)


class ImageUploadError(ImageGeneratorServiceError):
    """
    Raised when image upload to hosting service fails.
    """

    def __init__(
        self,
        message: str,
        provider: Optional[str] = None,
        status_code: Optional[int] = None,
        response_data: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize image upload error.

        Args:
            message (str): Error message
            provider (Optional[str]): Image hosting provider
            status_code (Optional[int]): HTTP status code
            response_data (Optional[Dict[str, Any]]): Response data from provider
        """
        details = {}

        if provider:
            details["provider"] = provider
        if status_code is not None:
            details["status_code"] = status_code
        if response_data:
            details["response_data"] = response_data

        super().__init__(message, "IMAGE_UPLOAD_ERROR", details)


class ConfigurationError(ImageGeneratorServiceError):
    """
    Raised when service configuration is invalid.
    """

    def __init__(self, message: str, config_key: Optional[str] = None, config_value: Any = None):
        """
        Initialize configuration error.

        Args:
            message (str): Error message
            config_key (Optional[str]): Configuration key that's invalid
            config_value (Any): Invalid configuration value
        """
        details = {}

        if config_key:
            details["config_key"] = config_key
        if config_value is not None:
            details["config_value"] = str(config_value)

        super().__init__(message, "CONFIGURATION_ERROR", details)


class ResourceError(ImageGeneratorServiceError):
    """
    Raised when system resources are insufficient or unavailable.
    """

    def __init__(
        self,
        message: str,
        resource_type: Optional[str] = None,
        available: Optional[float] = None,
        required: Optional[float] = None,
    ):
        """
        Initialize resource error.

        Args:
            message (str): Error message
            resource_type (Optional[str]): Type of resource (memory, disk, etc.)
            available (Optional[float]): Available resource amount
            required (Optional[float]): Required resource amount
        """
        details = {}

        if resource_type:
            details["resource_type"] = resource_type
        if available is not None:
            details["available"] = available
        if required is not None:
            details["required"] = required

        super().__init__(message, "RESOURCE_ERROR", details)


class SafetyError(ImageGeneratorServiceError):
    """
    Raised when content safety checks fail.
    """

    def __init__(
        self, message: str, prompt: Optional[str] = None, safety_score: Optional[float] = None
    ):
        """
        Initialize safety error.

        Args:
            message (str): Error message
            prompt (Optional[str]): Prompt that failed safety check
            safety_score (Optional[float]): Safety score (if applicable)
        """
        details = {}

        if prompt:
            details["prompt"] = prompt
        if safety_score is not None:
            details["safety_score"] = safety_score

        super().__init__(message, "SAFETY_ERROR", details)


class RateLimitError(ImageGeneratorServiceError):
    """
    Raised when rate limiting is triggered.
    """

    def __init__(
        self,
        message: str,
        limit: Optional[int] = None,
        window_seconds: Optional[int] = None,
        retry_after: Optional[int] = None,
    ):
        """
        Initialize rate limit error.

        Args:
            message (str): Error message
            limit (Optional[int]): Rate limit threshold
            window_seconds (Optional[int]): Rate limit window in seconds
            retry_after (Optional[int]): Seconds until retry is allowed
        """
        details = {}

        if limit is not None:
            details["limit"] = limit
        if window_seconds is not None:
            details["window_seconds"] = window_seconds
        if retry_after is not None:
            details["retry_after"] = retry_after

        super().__init__(message, "RATE_LIMIT_ERROR", details)


class URLDownloadError(ImageGeneratorServiceError):
    """
    Exception raised when URL image download fails.

    This exception is raised when there are issues downloading images from URLs,
    including network errors, invalid responses, or file processing errors.
    """

    def __init__(
        self,
        message: str,
        error_code: str = "URL_DOWNLOAD_ERROR",
        details: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize URL download error.

        Args:
            message (str): Error message
            error_code (str): Specific error code
            details (Optional[Dict[str, Any]]): Additional error details
        """
        super().__init__(message, error_code, details)
