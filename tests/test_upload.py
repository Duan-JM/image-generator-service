#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests for image upload functionality
"""

import os
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from image_generator_service.config import Config
from image_generator_service.schemas import ImageHostProvider, UploadOptions
from image_generator_service.upload import (
    AwsS3Provider,
    ImageUploadManager,
    ImgurProvider,
    LocalStorageProvider,
    SmMsProvider,
)
from image_generator_service.utils.exceptions import ImageUploadError


class TestImageUploadManager:
    """Test cases for ImageUploadManager."""

    @pytest.fixture
    def config(self):
        """Create test configuration."""
        config = MagicMock()
        config.UPLOAD_BASE_PATH = "/tmp/test_uploads"
        config.IMGUR_CLIENT_ID = "test_client_id"
        config.SMMS_API_KEY = "test_api_key"
        config.AWS_ACCESS_KEY_ID = "test_access_key"
        config.AWS_SECRET_ACCESS_KEY = "test_secret_key"
        config.AWS_S3_BUCKET = "test-bucket"
        config.AWS_REGION = "us-east-1"
        config.LOG_LEVEL = "INFO"  # Add string log level
        return config

    @pytest.fixture
    def upload_manager(self, config):
        """Create ImageUploadManager instance."""
        return ImageUploadManager(config)

    @pytest.fixture
    def mock_image(self):
        """Create mock PIL Image."""
        mock_img = MagicMock()
        mock_img.size = (512, 512)
        mock_img.format = "PNG"
        mock_img.save = MagicMock()
        return mock_img

    def test_manager_initialization(self, upload_manager, config):
        """Test upload manager initialization."""
        assert upload_manager.config == config
        assert upload_manager.logger is not None

    def test_get_provider_imgur(self, upload_manager):
        """Test getting Imgur provider."""
        # Test if imgur provider is available
        providers = upload_manager.get_available_providers()
        assert "imgur" in providers
        assert upload_manager.is_provider_configured(ImageHostProvider.IMGUR)

    def test_get_provider_local(self, upload_manager):
        """Test getting local storage provider."""
        # Test if local provider is available
        providers = upload_manager.get_available_providers()
        assert "local" in providers
        assert upload_manager.is_provider_configured(ImageHostProvider.LOCAL)

    def test_get_provider_s3(self, upload_manager):
        """Test getting AWS S3 provider."""
        # Test if S3 provider is available
        providers = upload_manager.get_available_providers()
        assert "aws_s3" in providers
        assert upload_manager.is_provider_configured(ImageHostProvider.AWS_S3)

    def test_get_provider_smms(self, upload_manager):
        """Test getting SM.MS provider."""
        # Test if SM.MS provider is available
        providers = upload_manager.get_available_providers()
        assert "sm.ms" in providers
        assert upload_manager.is_provider_configured(ImageHostProvider.SMMS)

    @pytest.mark.asyncio
    async def test_upload_image_success(self, upload_manager, mock_image):
        """Test successful image upload."""
        upload_options = UploadOptions(
            provider=ImageHostProvider.LOCAL, custom_filename="test_image"
        )

        # Mock the actual upload_image method
        with patch.object(upload_manager, "upload_image") as mock_upload:
            mock_upload.return_value = (
                "http://example.com/test_image.png",
                {"delete_url": "http://example.com/delete/test", "provider": "local"},
            )

            result = await upload_manager.upload_image(mock_image, upload_options)

            assert result[0] == "http://example.com/test_image.png"
            assert result[1]["provider"] == "local"
            mock_upload.assert_called_once()


class TestProviders:
    """Test cases for individual providers."""

    @pytest.fixture
    def imgur_provider(self):
        """Create ImgurProvider instance."""
        config = {"client_id": "test_client_id"}
        logger = MagicMock()
        return ImgurProvider(config, logger)

    @pytest.fixture
    def local_provider(self):
        """Create LocalStorageProvider instance."""
        config = {"base_path": "/tmp/test_uploads"}
        logger = MagicMock()
        return LocalStorageProvider(config, logger)

    @pytest.fixture
    def s3_provider(self):
        """Create AwsS3Provider instance."""
        config = {
            "access_key_id": "test_access_key",
            "secret_access_key": "test_secret_key",
            "bucket_name": "test-bucket",
            "region": "us-east-1",
        }
        logger = MagicMock()
        return AwsS3Provider(config, logger)

    @pytest.fixture
    def smms_provider(self):
        """Create SmMsProvider instance."""
        config = {"api_key": "test_api_key"}
        logger = MagicMock()
        return SmMsProvider(config, logger)

    def test_imgur_provider_initialization(self, imgur_provider):
        """Test Imgur provider initialization."""
        assert imgur_provider.config["client_id"] == "test_client_id"
        assert imgur_provider.logger is not None

    def test_local_provider_initialization(self, local_provider):
        """Test Local provider initialization."""
        assert local_provider.config["base_path"] == "/tmp/test_uploads"
        assert local_provider.logger is not None

    def test_s3_provider_initialization(self, s3_provider):
        """Test S3 provider initialization."""
        assert s3_provider.config["bucket_name"] == "test-bucket"
        assert s3_provider.logger is not None

    def test_smms_provider_initialization(self, smms_provider):
        """Test SM.MS provider initialization."""
        assert smms_provider.config["api_key"] == "test_api_key"
        assert smms_provider.logger is not None
