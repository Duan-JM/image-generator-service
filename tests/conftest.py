#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pytest configuration for image generator service tests
"""

import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

# Add src to Python path
project_root = Path(__file__).parent.parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

# Mock diffusers and other heavy dependencies before any imports
sys.modules["diffusers"] = MagicMock()
sys.modules["diffusers.utils"] = MagicMock()
sys.modules["diffusers"].StableDiffusionPipeline = MagicMock()
sys.modules["diffusers"].DPMSolverMultistepScheduler = MagicMock()
sys.modules["diffusers"].utils.logging = MagicMock()

# Mock torch as well to avoid GPU/CUDA issues in testing
sys.modules["torch"] = MagicMock()
sys.modules["torch"].cuda = MagicMock()
sys.modules["torch"].cuda.is_available = MagicMock(return_value=False)
sys.modules["torch"].device = MagicMock()
sys.modules["torch"].float16 = MagicMock()
sys.modules["torch"].Generator = MagicMock()
sys.modules["torch"].manual_seed = MagicMock()

# Mock transformers
sys.modules["transformers"] = MagicMock()
sys.modules["transformers"].CLIPTokenizer = MagicMock()

# Mock accelerate
sys.modules["accelerate"] = MagicMock()


@pytest.fixture(scope="session")
def test_config():
    """Test configuration fixture."""
    return {
        "DEBUG": True,
        "MODEL_NAME": "test-model",
        "DEVICE": "cpu",
        "ENABLE_SAFETY_CHECKER": False,
        "REQUEST_TIMEOUT": 30,
        "MAX_IMAGES_PER_REQUEST": 1,
    }


@pytest.fixture
def mock_config():
    """Mock configuration for testing."""

    class MockConfig:
        DEBUG = True
        MODEL_NAME = "test-model"
        DEVICE = "cpu"
        ENABLE_SAFETY_CHECKER = False
        REQUEST_TIMEOUT = 30
        MAX_IMAGES_PER_REQUEST = 1
        API_PORT = 8000
        API_HOST = "0.0.0.0"
        LOG_LEVEL = "INFO"
        SERVICE_VERSION = "1.0.0"
        HOST = "0.0.0.0"
        PORT = 8000
        WORKERS = 1
        MAX_IMAGE_SIZE_MB = 10  # Added missing attribute

    return MockConfig()


@pytest.fixture
def mock_image():
    """Mock PIL image for testing."""
    mock_img = MagicMock()
    mock_img.size = (512, 512)
    mock_img.format = "PNG"
    mock_img.save = MagicMock()
    return mock_img
