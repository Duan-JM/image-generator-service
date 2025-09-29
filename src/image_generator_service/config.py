#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Configuration Management for Image Generator Service

This module provides configuration management for the image generator service,
supporting environment variables, configuration files, and default values.

Author: Your Name
Date: 2025年9月29日
Version: 1.0.0
"""

import logging
import os
from dataclasses import dataclass, field
from typing import Optional, Union, List, Dict, Any


@dataclass
class Config:
    """
    Configuration class for Image Generator Service.

    This class manages all configuration parameters for the service,
    including server settings, model configuration, image hosting options, and logging.

    Attributes:
        HOST (str): Server host address
        PORT (int): Server port number
        DEBUG (bool): Debug mode flag
        WORKERS (int): Number of worker processes
        MODEL_NAME (str): Name of the diffusion model to use
        DEVICE (Union[int, str]): Device for model inference
        LOG_LEVEL (str): Logging level
        SERVICE_VERSION (str): Service version
        MAX_PROMPT_LENGTH (int): Maximum allowed prompt length
        MAX_BATCH_SIZE (int): Maximum batch size for processing
        REQUEST_TIMEOUT (int): Request timeout in seconds
        MODEL_CACHE_DIR (str): Directory for model caching
        
        # Image generation settings
        DEFAULT_WIDTH (int): Default image width
        DEFAULT_HEIGHT (int): Default image height
        DEFAULT_STEPS (int): Default inference steps
        DEFAULT_GUIDANCE_SCALE (float): Default guidance scale
        MAX_WIDTH (int): Maximum allowed image width
        MAX_HEIGHT (int): Maximum allowed image height
        MAX_STEPS (int): Maximum allowed inference steps
        
        # Image hosting settings
        AUTO_UPLOAD (bool): Whether to automatically upload to image hosting
        IMAGE_HOST_PROVIDER (str): Image hosting provider (imgur, sm.ms, etc.)
        IMAGE_HOST_API_KEY (str): API key for image hosting
        LOCAL_SAVE_PATH (str): Local directory to save images
        MAX_IMAGE_SIZE_MB (int): Maximum image size in MB
    """

    # Server configuration
    HOST: str = field(default_factory=lambda: os.getenv("IMG_GEN_HOST", os.getenv("HOST", "0.0.0.0")))
    PORT: int = field(default_factory=lambda: int(os.getenv("IMG_GEN_PORT", os.getenv("PORT", "8000"))))
    DEBUG: bool = field(
        default_factory=lambda: os.getenv("IMG_GEN_DEBUG", os.getenv("DEBUG", "False")).lower() == "true"
    )
    WORKERS: int = field(default_factory=lambda: int(os.getenv("IMG_GEN_WORKERS", os.getenv("WORKERS", "1"))))

    # Model configuration
    MODEL_NAME: str = field(
        default_factory=lambda: os.getenv(
            "IMG_GEN_MODEL_NAME", "runwayml/stable-diffusion-v1-5"
        )
    )
    DEVICE: Union[int, str] = field(
        default_factory=lambda: os.getenv("IMG_GEN_DEVICE", "auto")
    )
    MODEL_CACHE_DIR: str = field(
        default_factory=lambda: os.getenv("IMG_GEN_MODEL_CACHE_DIR", "./models")
    )

    # Service configuration
    SERVICE_VERSION: str = field(default_factory=lambda: os.getenv("IMG_GEN_VERSION", "1.0.0"))
    LOG_LEVEL: str = field(
        default_factory=lambda: os.getenv("IMG_GEN_LOG_LEVEL", os.getenv("LOG_LEVEL", "INFO"))
    )
    MAX_PROMPT_LENGTH: int = field(
        default_factory=lambda: int(os.getenv("IMG_GEN_MAX_PROMPT_LENGTH", "500"))
    )
    MAX_BATCH_SIZE: int = field(
        default_factory=lambda: int(os.getenv("IMG_GEN_MAX_BATCH_SIZE", "4"))
    )
    REQUEST_TIMEOUT: int = field(
        default_factory=lambda: int(os.getenv("IMG_GEN_REQUEST_TIMEOUT", "300"))
    )

    # Image generation settings
    DEFAULT_WIDTH: int = field(
        default_factory=lambda: int(os.getenv("IMG_GEN_DEFAULT_WIDTH", "512"))
    )
    DEFAULT_HEIGHT: int = field(
        default_factory=lambda: int(os.getenv("IMG_GEN_DEFAULT_HEIGHT", "512"))
    )
    DEFAULT_STEPS: int = field(
        default_factory=lambda: int(os.getenv("IMG_GEN_DEFAULT_STEPS", "20"))
    )
    DEFAULT_GUIDANCE_SCALE: float = field(
        default_factory=lambda: float(os.getenv("IMG_GEN_DEFAULT_GUIDANCE_SCALE", "7.5"))
    )
    MAX_WIDTH: int = field(
        default_factory=lambda: int(os.getenv("IMG_GEN_MAX_WIDTH", "1024"))
    )
    MAX_HEIGHT: int = field(
        default_factory=lambda: int(os.getenv("IMG_GEN_MAX_HEIGHT", "1024"))
    )
    MAX_STEPS: int = field(
        default_factory=lambda: int(os.getenv("IMG_GEN_MAX_STEPS", "50"))
    )

    # Image hosting settings
    AUTO_UPLOAD: bool = field(
        default_factory=lambda: os.getenv("IMG_GEN_AUTO_UPLOAD", "True").lower() == "true"
    )
    IMAGE_HOST_PROVIDER: str = field(
        default_factory=lambda: os.getenv("IMG_GEN_IMAGE_HOST_PROVIDER", "imgur")
    )
    IMAGE_HOST_API_KEY: str = field(
        default_factory=lambda: os.getenv("IMG_GEN_IMAGE_HOST_API_KEY", "")
    )
    LOCAL_SAVE_PATH: str = field(
        default_factory=lambda: os.getenv("IMG_GEN_LOCAL_SAVE_PATH", "./generated_images")
    )
    MAX_IMAGE_SIZE_MB: int = field(
        default_factory=lambda: int(os.getenv("IMG_GEN_MAX_IMAGE_SIZE_MB", "10"))
    )

    # Safety and content filtering
    ENABLE_SAFETY_CHECKER: bool = field(
        default_factory=lambda: os.getenv("IMG_GEN_ENABLE_SAFETY_CHECKER", "True").lower() == "true"
    )
    
    # Additional image hosting providers configuration
    IMGUR_CLIENT_ID: str = field(
        default_factory=lambda: os.getenv("IMGUR_CLIENT_ID", "")
    )
    SMMS_API_KEY: str = field(
        default_factory=lambda: os.getenv("SMMS_API_KEY", "")
    )
    
    # AWS S3 configuration (optional)
    AWS_ACCESS_KEY_ID: str = field(
        default_factory=lambda: os.getenv("AWS_ACCESS_KEY_ID", "")
    )
    AWS_SECRET_ACCESS_KEY: str = field(
        default_factory=lambda: os.getenv("AWS_SECRET_ACCESS_KEY", "")
    )
    AWS_BUCKET_NAME: str = field(
        default_factory=lambda: os.getenv("AWS_BUCKET_NAME", "")
    )
    AWS_REGION: str = field(
        default_factory=lambda: os.getenv("AWS_REGION", "us-east-1")
    )

    def __post_init__(self):
        """
        Post-initialization validation and setup.
        """
        self._validate_config()
        self._setup_directories()
        self._resolve_device()

    def _validate_config(self):
        """
        Validate configuration parameters.
        
        Raises:
            ValueError: If configuration is invalid
        """
        if not isinstance(self.PORT, int) or self.PORT < 1 or self.PORT > 65535:
            raise ValueError(f"Invalid port number: {self.PORT}")
            
        if not isinstance(self.WORKERS, int) or self.WORKERS < 1:
            raise ValueError(f"Invalid number of workers: {self.WORKERS}")
            
        if self.MAX_PROMPT_LENGTH < 1:
            raise ValueError(f"Invalid max prompt length: {self.MAX_PROMPT_LENGTH}")
            
        if self.MAX_BATCH_SIZE < 1:
            raise ValueError(f"Invalid max batch size: {self.MAX_BATCH_SIZE}")
            
        if self.DEFAULT_WIDTH < 128 or self.DEFAULT_HEIGHT < 128:
            raise ValueError("Image dimensions must be at least 128x128")
            
        if self.DEFAULT_WIDTH > self.MAX_WIDTH or self.DEFAULT_HEIGHT > self.MAX_HEIGHT:
            raise ValueError("Default dimensions cannot exceed maximum dimensions")
            
        if self.LOG_LEVEL.upper() not in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            raise ValueError(f"Invalid log level: {self.LOG_LEVEL}")
            
        # Validate image hosting provider
        valid_providers = ["imgur", "sm.ms", "aws_s3", "local"]
        if self.IMAGE_HOST_PROVIDER.lower() not in valid_providers:
            raise ValueError(f"Invalid image host provider: {self.IMAGE_HOST_PROVIDER}. Valid options: {valid_providers}")

    def _setup_directories(self):
        """
        Create necessary directories if they don't exist.
        """
        import os
        from pathlib import Path
        
        # Create model cache directory
        Path(self.MODEL_CACHE_DIR).mkdir(parents=True, exist_ok=True)
        
        # Create local save directory if using local storage
        if not self.AUTO_UPLOAD or self.IMAGE_HOST_PROVIDER.lower() == "local":
            Path(self.LOCAL_SAVE_PATH).mkdir(parents=True, exist_ok=True)
            
        # Create logs directory
        Path("./logs").mkdir(parents=True, exist_ok=True)

    def _resolve_device(self):
        """
        Resolve device configuration for PyTorch.
        """
        if self.DEVICE == "auto":
            try:
                import torch
                if torch.cuda.is_available():
                    self.DEVICE = "cuda"
                elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                    self.DEVICE = "mps"
                else:
                    self.DEVICE = "cpu"
            except ImportError:
                self.DEVICE = "cpu"

    def get_log_config(self) -> Dict[str, Any]:
        """
        Get logging configuration dictionary.
        
        Returns:
            Dict[str, Any]: Logging configuration
        """
        return {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "standard": {
                    "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                    "datefmt": "%Y-%m-%d %H:%M:%S",
                },
                "detailed": {
                    "format": "%(asctime)s [%(levelname)s] %(name)s:%(lineno)d: %(message)s",
                    "datefmt": "%Y-%m-%d %H:%M:%S",
                },
            },
            "handlers": {
                "console": {
                    "level": self.LOG_LEVEL,
                    "class": "logging.StreamHandler",
                    "formatter": "standard",
                },
                "file": {
                    "level": self.LOG_LEVEL,
                    "class": "logging.handlers.RotatingFileHandler",
                    "filename": "./logs/image_generator_service.log",
                    "maxBytes": 10485760,  # 10MB
                    "backupCount": 5,
                    "formatter": "detailed",
                },
            },
            "loggers": {
                "": {  # root logger
                    "handlers": ["console", "file"],
                    "level": self.LOG_LEVEL,
                    "propagate": False,
                },
                "image_generator_service": {
                    "handlers": ["console", "file"],
                    "level": self.LOG_LEVEL,
                    "propagate": False,
                },
            },
        }

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert configuration to dictionary.
        
        Returns:
            Dict[str, Any]: Configuration dictionary
        """
        return {
            field.name: getattr(self, field.name)
            for field in self.__dataclass_fields__.values()
        }

    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]) -> "Config":
        """
        Create configuration from dictionary.
        
        Args:
            config_dict (Dict[str, Any]): Configuration dictionary
            
        Returns:
            Config: Configuration instance
        """
        return cls(**config_dict)

    def __str__(self) -> str:
        """
        String representation of configuration (without sensitive data).
        
        Returns:
            str: Configuration string
        """
        config_dict = self.to_dict()
        # Hide sensitive information
        sensitive_keys = [
            "IMAGE_HOST_API_KEY", "IMGUR_CLIENT_ID", "SMMS_API_KEY",
            "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"
        ]
        
        for key in sensitive_keys:
            if key in config_dict and config_dict[key]:
                config_dict[key] = "***HIDDEN***"
                
        return f"Config({config_dict})"
