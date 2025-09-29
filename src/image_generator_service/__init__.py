#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Image Generator Service

A production-ready Text-to-Image generation service with automatic image hosting support.

Author: Your Name
Date: 2025年9月29日
Version: 1.0.0
"""

# Use lazy imports to avoid importing heavy dependencies during testing
from .config import Config

__version__ = "1.0.0"
__author__ = "Your Name"
__email__ = "your.email@example.com"


def get_service():
    """Lazy import of ImageGeneratorService."""
    from .app import ImageGeneratorService

    return ImageGeneratorService


def get_cli():
    """Lazy import of ImageGeneratorCLI."""
    from .cli import ImageGeneratorCLI

    return ImageGeneratorCLI


__all__ = ["Config", "get_service", "get_cli"]
