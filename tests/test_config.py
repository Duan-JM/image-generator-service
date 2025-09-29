#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests for configuration module
"""

import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from image_generator_service.config import Config


class TestConfig:
    """Test cases for Config class."""

    def test_default_config(self):
        """Test default configuration values."""
        config = Config()

        assert config.HOST == "0.0.0.0"
        assert config.PORT == 8000
        assert config.DEBUG is False
        assert config.WORKERS == 1
        assert config.MODEL_NAME == "runwayml/stable-diffusion-v1-5"
        # Device detection varies by platform (auto -> cpu/cuda/mps)
        assert config.DEVICE in ["auto", "cpu", "cuda", "mps"]
        assert config.REQUEST_TIMEOUT == 300

    def test_environment_variables(self, monkeypatch):
        """Test configuration from environment variables."""
        monkeypatch.setenv("IMG_GEN_HOST", "127.0.0.1")
        monkeypatch.setenv("IMG_GEN_PORT", "9000")
        monkeypatch.setenv("IMG_GEN_DEBUG", "true")
        monkeypatch.setenv("IMG_GEN_WORKERS", "4")
        monkeypatch.setenv("IMG_GEN_MODEL_NAME", "test-model")
        monkeypatch.setenv("IMG_GEN_DEVICE", "cpu")
        monkeypatch.setenv("IMG_GEN_LOG_LEVEL", "DEBUG")

        config = Config()

        assert config.HOST == "127.0.0.1"
        assert config.PORT == 9000
        assert config.DEBUG is True
        assert config.WORKERS == 4
        assert config.MODEL_NAME == "test-model"
        assert config.DEVICE == "cpu"
        assert config.LOG_LEVEL == "DEBUG"

    def test_from_dict(self):
        """Test configuration from dictionary."""
        config_dict = {
            "HOST": "192.168.1.1",
            "PORT": 8080,
            "DEBUG": True,
            "MODEL_NAME": "custom-model",
            "LOG_LEVEL": "ERROR",
        }

        config = Config.from_dict(config_dict)

        assert config.HOST == "192.168.1.1"
        assert config.PORT == 8080
        assert config.DEBUG is True
        assert config.MODEL_NAME == "custom-model"
        assert config.LOG_LEVEL == "ERROR"

    def test_directory_creation(self):
        """Test that directories are created."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Config.from_dict(
                {
                    "MODEL_CACHE_DIR": str(Path(temp_dir) / "models"),
                    "LOCAL_SAVE_PATH": str(Path(temp_dir) / "images"),
                    "AUTO_UPLOAD": False,  # This will ensure LOCAL_SAVE_PATH is created
                }
            )

            assert Path(config.MODEL_CACHE_DIR).exists()
            assert Path(config.LOCAL_SAVE_PATH).exists()

    def test_to_dict(self):
        """Test configuration serialization to dictionary."""
        config = Config()
        config_dict = config.to_dict()

        assert isinstance(config_dict, dict)
        assert "HOST" in config_dict
        assert "PORT" in config_dict
        assert "MODEL_NAME" in config_dict

    def test_device_resolution_cpu(self):
        """Test device resolution for CPU."""
        with patch("torch.cuda.is_available", return_value=False), patch(
            "torch.backends.mps.is_available", return_value=False
        ):
            config = Config(DEVICE="auto")
            # Should resolve to cpu when no GPU available
            assert config.DEVICE == "cpu"

    def test_validation_port_range(self):
        """Test port validation."""
        # Valid port
        config = Config(PORT=8000)
        assert config.PORT == 8000

        # Port validation is handled by the config class
        # Test if extremely high ports work
        config = Config(PORT=65535)
        assert config.PORT == 65535

    def test_validation_log_level(self):
        """Test log level validation."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

        for level in valid_levels:
            config = Config(LOG_LEVEL=level)
            assert config.LOG_LEVEL == level

    def test_validation_model_name(self):
        """Test model name validation."""
        config = Config(MODEL_NAME="custom/model-name")
        assert config.MODEL_NAME == "custom/model-name"

    def test_bool_environment_parsing(self, monkeypatch):
        """Test boolean environment variable parsing."""
        # Test various boolean representations
        # Based on config implementation: .lower() == "true"
        test_cases = [
            ("true", True),
            ("True", True),  # "True".lower() == "true" is True
            ("TRUE", True),  # "TRUE".lower() == "true" is True
            ("1", False),  # Config only accepts "true" (case insensitive)
            ("false", False),
            ("False", False),
            ("0", False),
            ("", False),  # Empty string
        ]

        for env_val, expected in test_cases:
            monkeypatch.setenv("IMG_GEN_DEBUG", env_val)
            config = Config()
            assert config.DEBUG == expected, f"Expected {env_val} -> {expected}, got {config.DEBUG}"
