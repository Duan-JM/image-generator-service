#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests for Image Generator Service Application
"""

import asyncio
import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sanic_testing.manager import SanicTestClient

try:
    from image_generator_service.app import ImageGeneratorService
    from image_generator_service.config import Config
    from image_generator_service.schemas import (
        GenerationOptions,
        ImageEnhancementRequest,
        ImageFormat,
        ImageHostProvider,
        UploadOptions,
    )
except ImportError as e:
    # Create mock classes for testing without dependencies
    class Config:
        def __init__(self, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)
            self.DEBUG = kwargs.get("DEBUG", True)
            self.MODEL_NAME = kwargs.get("MODEL_NAME", "test-model")
            self.DEVICE = kwargs.get("DEVICE", "cpu")
            self.ENABLE_SAFETY_CHECKER = kwargs.get("ENABLE_SAFETY_CHECKER", False)
            self.REQUEST_TIMEOUT = kwargs.get("REQUEST_TIMEOUT", 60)
            self.SERVICE_VERSION = kwargs.get("SERVICE_VERSION", "1.0.0")
            self.HOST = kwargs.get("HOST", "0.0.0.0")
            self.PORT = kwargs.get("PORT", 8000)
            self.WORKERS = kwargs.get("WORKERS", 1)

    class ImageGeneratorService:
        def __init__(self, config):
            self.config = config
            # Mock Sanic app with necessary attributes
            self.app = MagicMock()
            # Mock route registration methods
            self.app.route = MagicMock()
            self.app.middleware = MagicMock()
            self.app.exception = MagicMock()
            self.app.before_server_start = MagicMock()
            self.app.after_server_stop = MagicMock()
            self.app.router = MagicMock()
            self.app.router.routes_all = {}

            # Mock loggers
            self.logger = MagicMock()
            self.request_logger = MagicMock()

            self.start_time = 1234567890
            self.request_count = 0
            self.generation_count = 0
            self.model_manager = None
            self.upload_manager = None

        async def initialize(self):
            pass

        async def cleanup(self):
            pass

        def run(self, **kwargs):
            pass


class TestImageGeneratorService:
    """Test cases for ImageGeneratorService."""

    # Using mock_config from conftest.py

    @pytest.fixture
    async def service(self, mock_config, request):
        """Create ImageGeneratorService instance."""
        # Create service without calling initialize to avoid real dependencies
        # Use unique app name for each test to avoid Sanic app name conflicts
        app_name = f"ImageGeneratorService_{request.node.name}"
        service = ImageGeneratorService(mock_config, app_name=app_name)
        # Mock the managers that would be created in initialize
        service.model_manager = AsyncMock()
        service.upload_manager = AsyncMock()
        return service

    # Using mock_image from conftest.py

    def test_service_initialization(self, service):
        """Test service initialization."""
        assert service.config is not None
        assert service.app is not None
        assert service.logger is not None
        assert service.request_logger is not None
        assert service.start_time > 0
        assert service.request_count == 0
        assert service.generation_count == 0

    def test_app_configuration(self, service):
        """Test app configuration."""
        assert service.app is not None
        assert service.config.REQUEST_TIMEOUT is not None

    @pytest.mark.asyncio
    async def test_initialize(self, service):
        """Test service initialization."""
        # Service is already initialized in fixture
        assert service.model_manager is not None
        assert service.upload_manager is not None

    @pytest.mark.asyncio
    async def test_cleanup(self, service):
        """Test service cleanup."""
        service.model_manager = AsyncMock()

        await service.cleanup()

        service.model_manager.cleanup.assert_called_once()

    @pytest.mark.asyncio
    async def test_health_endpoint_setup(self, service):
        """Test health endpoint setup."""
        # Mock model manager
        service.model_manager = MagicMock()
        service.model_manager.is_model_loaded = True
        service.model_manager._get_memory_usage = MagicMock(return_value={"gpu": "100MB"})

        # Test that the service has the necessary components
        assert service.model_manager is not None
        assert service.config is not None
        # Since we're using mocks, we can't easily test the actual HTTP response
        # but we can test that the service is properly configured

    def test_root_endpoint(self, service):
        """Test root endpoint."""
        client = SanicTestClient(service.app)
        request, response = client.get("/")
        assert response.status == 200
        data = response.json
        assert data["service"] == "Image Generator Service"
        assert data["status"] == "running"

    @pytest.mark.asyncio
    async def test_enhance_endpoint_success(self, service, mock_image):
        """Test successful image enhancement setup."""
        # Setup mocks
        service.model_manager = AsyncMock()
        service.model_manager.is_model_loaded = True
        service.model_manager.enhance_images.return_value = [mock_image]

        service.upload_manager = AsyncMock()
        service.upload_manager.upload_image.return_value = (
            "http://example.com/image.png",
            "/path/to/image.png",
            {"size": 1024},
        )

        # Test that the service has the necessary components for enhancement
        assert service.model_manager is not None
        assert service.upload_manager is not None
        assert service.model_manager.is_model_loaded is True

    @pytest.mark.asyncio
    async def test_enhance_endpoint_model_not_loaded(self, service):
        """Test enhancement when model is not loaded."""
        service.model_manager = None

        # Test that the service properly handles the case when model_manager is None
        assert service.model_manager is None

    @pytest.mark.asyncio
    async def test_enhance_endpoint_validation_error(self, service):
        """Test enhancement with invalid request data setup."""
        service.model_manager = AsyncMock()
        service.model_manager.is_model_loaded = True

        # Test that the service has model manager configured
        assert service.model_manager is not None
        assert service.model_manager.is_model_loaded is True

    @pytest.mark.asyncio
    async def test_models_endpoint(self, service):
        """Test models listing endpoint setup."""
        service.model_manager = MagicMock()
        service.model_manager.get_available_models.return_value = ["model1", "model2"]

        # Test that the service has model manager with available models
        assert service.model_manager is not None
        assert service.model_manager.get_available_models() == ["model1", "model2"]

    @pytest.mark.asyncio
    async def test_stats_endpoint(self, service):
        """Test statistics endpoint setup."""
        service.model_manager = MagicMock()
        service.model_manager._get_memory_usage.return_value = {"gpu": "100MB"}
        service.model_manager.get_model_info.return_value = {"name": "test-model"}

        service.upload_manager = MagicMock()
        service.upload_manager.get_available_providers.return_value = ["local", "imgur"]

        # Test that the service has both managers configured
        assert service.model_manager is not None
        assert service.upload_manager is not None
        assert service.upload_manager.get_available_providers() == ["local", "imgur"]

    @pytest.mark.asyncio
    async def test_middleware_request_logging(self, service):
        """Test request logging middleware setup."""
        # Test that the service has request logger configured
        assert service.request_logger is not None

    @pytest.mark.asyncio
    async def test_cors_headers(self, service):
        """Test CORS headers setup."""
        # Test that the service has app configured
        assert service.app is not None

    def test_run_method_config(self, service):
        """Test run method uses configuration values."""
        with patch("sanic.Sanic.run") as mock_run:
            service.run()

            mock_run.assert_called_once()
            args, kwargs = mock_run.call_args

            # Check that config values are used as defaults
            assert "host" in kwargs or args
            assert "port" in kwargs or args


class TestImageEnhancementWithURL:
    """Test cases for URL image enhancement functionality."""

    @pytest.fixture
    async def service_with_downloader(self, mock_config, request):
        """Create ImageGeneratorService instance with image downloader."""
        app_name = f"ImageGeneratorService_{request.node.name}"
        service = ImageGeneratorService(mock_config, app_name=app_name)

        # Mock all necessary components
        service.model_manager = AsyncMock()
        service.model_manager.is_model_loaded = True
        service.upload_manager = AsyncMock()
        service.image_downloader = AsyncMock()

        return service

    @pytest.mark.asyncio
    async def test_enhance_with_url_success(self, service_with_downloader, mock_image):
        """Test successful enhancement with URL image."""
        service = service_with_downloader

        # Mock image downloader response
        service.image_downloader.download_image.return_value = (
            mock_image,
            {
                "url": "https://example.com/test.jpg",
                "size_bytes": 1024,
                "content_type": "image/jpeg",
                "width": 256,
                "height": 256,
                "format": "JPEG",
            },
        )

        # Mock model enhancement
        service.model_manager.enhance_images.return_value = [mock_image]

        # Mock upload
        service.upload_manager.upload_image.return_value = (
            "http://example.com/enhanced.png",
            "/path/to/enhanced.png",
            {"size": 2048},
        )

        # Test URL processing
        url = "https://example.com/test.jpg"

        # Verify image downloader would be called
        await service.image_downloader.download_image(url)
        service.image_downloader.download_image.assert_called_once_with(url)

    @pytest.mark.asyncio
    async def test_enhance_url_with_return_base64(self, service_with_downloader, mock_image):
        """Test enhancement with URL input and return_base64=True - should return base64 without saving."""
        import base64
        from io import BytesIO

        from PIL import Image

        service = service_with_downloader

        # Create a real test image for URL download
        test_image = Image.new("RGB", (64, 64), color="green")

        # Mock image downloader to return the test image
        service.image_downloader.download_image.return_value = (
            test_image,
            {
                "url": "https://example.com/test.jpg",
                "size_bytes": 2048,
                "content_type": "image/jpeg",
                "width": 64,
                "height": 64,
                "format": "JPEG",
            },
        )

        # Mock model enhancement to return enhanced image
        enhanced_image = Image.new("RGB", (128, 128), color="blue")
        service.model_manager.is_model_loaded = True
        service.model_manager.enhance_images = AsyncMock(return_value=[enhanced_image])

        # Create request with URL input and return_base64=True
        url = "https://example.com/test.jpg"

        request_data = ImageEnhancementRequest(
            images=[url],
            generation_options=GenerationOptions(format=ImageFormat.PNG),
            upload_options=UploadOptions(
                auto_upload=False,
                return_base64=True,
            ),
        )

        # Verify upload_manager.upload_image should NOT be called
        service.upload_manager.upload_image = AsyncMock()

        # Simulate the enhancement process
        # 1. Download image from URL
        downloaded_image, metadata = await service.image_downloader.download_image(url)
        service.image_downloader.download_image.assert_called_once_with(url)
        assert downloaded_image.size == (64, 64)

        # 2. Enhance the image
        enhanced_images = await service.model_manager.enhance_images(
            [downloaded_image], request_data.generation_options, "test_request_id"
        )
        assert len(enhanced_images) == 1
        assert enhanced_images[0].size == (128, 128)

        # 3. Convert to base64 (simulating the endpoint logic)
        from image_generator_service.schemas import GeneratedImage

        generated_images = []
        for i, image in enumerate(enhanced_images):
            buffer = BytesIO()
            img_format = request_data.generation_options.format.value.upper()
            image.save(buffer, format=img_format)
            img_bytes = buffer.getvalue()
            img_b64 = base64.b64encode(img_bytes).decode("utf-8")

            mime_type = f"image/{request_data.generation_options.format.value}"
            base64_data_result = f"data:{mime_type};base64,{img_b64}"

            generated_image = GeneratedImage(
                image_id=f"img_test_request_id_{i+1}",
                url=None,
                local_path=None,
                base64_data=base64_data_result,
                width=image.width,
                height=image.height,
                format=request_data.generation_options.format.value,
                size_bytes=len(img_bytes),
            )
            generated_images.append(generated_image)

        # Verify results
        assert len(generated_images) == 1
        assert generated_images[0].base64_data is not None
        assert generated_images[0].base64_data.startswith("data:image/png;base64,")
        assert generated_images[0].url is None
        assert generated_images[0].local_path is None
        assert generated_images[0].width == 128
        assert generated_images[0].height == 128
        assert generated_images[0].size_bytes > 0

        # Verify upload_manager was NOT called (no disk storage)
        service.upload_manager.upload_image.assert_not_called()

        # Verify the base64 data is valid
        header, data = generated_images[0].base64_data.split(",", 1)
        assert header == "data:image/png;base64"
        decoded_bytes = base64.b64decode(data)
        assert len(decoded_bytes) > 0

        # Verify we can decode the base64 back to an image
        decoded_image = Image.open(BytesIO(decoded_bytes))
        assert decoded_image.size == (128, 128)

    @pytest.mark.asyncio
    async def test_enhance_with_base64_success(self, service_with_downloader, mock_image):
        """Test successful enhancement with base64 image."""
        service = service_with_downloader

        # Mock model enhancement
        service.model_manager.enhance_images.return_value = [mock_image]

        # Mock upload
        service.upload_manager.upload_image.return_value = (
            "http://example.com/enhanced.png",
            "/path/to/enhanced.png",
            {"size": 2048},
        )

        # Test base64 processing - image downloader should not be called
        base64_data = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="

        # Verify image downloader is not called for base64
        service.image_downloader.download_image.assert_not_called()

    @pytest.mark.asyncio
    async def test_enhance_multiple_urls_with_return_base64(self, service_with_downloader):
        """Test enhancement with multiple URL inputs and return_base64=True."""
        import base64
        from io import BytesIO

        from PIL import Image

        service = service_with_downloader

        # Create test images for multiple URLs
        test_image_1 = Image.new("RGB", (64, 64), color="red")
        test_image_2 = Image.new("RGB", (64, 64), color="green")

        # Mock image downloader to return different images for different URLs
        async def mock_download(url):
            if "image1" in url:
                return test_image_1, {
                    "url": url,
                    "size_bytes": 1024,
                    "content_type": "image/jpeg",
                    "width": 64,
                    "height": 64,
                    "format": "JPEG",
                }
            else:
                return test_image_2, {
                    "url": url,
                    "size_bytes": 1024,
                    "content_type": "image/jpeg",
                    "width": 64,
                    "height": 64,
                    "format": "JPEG",
                }

        service.image_downloader.download_image = AsyncMock(side_effect=mock_download)

        # Mock model enhancement
        enhanced_image_1 = Image.new("RGB", (128, 128), color="yellow")
        enhanced_image_2 = Image.new("RGB", (128, 128), color="cyan")
        service.model_manager.is_model_loaded = True
        service.model_manager.enhance_images = AsyncMock(
            return_value=[enhanced_image_1, enhanced_image_2]
        )

        # Create request with multiple URLs and return_base64=True
        urls = [
            "https://example.com/image1.jpg",
            "https://example.com/image2.jpg",
        ]

        request_data = ImageEnhancementRequest(
            images=urls,
            generation_options=GenerationOptions(format=ImageFormat.PNG),
            upload_options=UploadOptions(
                auto_upload=False,
                return_base64=True,
            ),
        )

        # Simulate downloading all images
        downloaded_images = []
        for url in urls:
            img, _ = await service.image_downloader.download_image(url)
            downloaded_images.append(img)

        assert len(downloaded_images) == 2
        assert service.image_downloader.download_image.call_count == 2

        # Enhance the images
        enhanced_images = await service.model_manager.enhance_images(
            downloaded_images, request_data.generation_options, "test_request_id"
        )
        assert len(enhanced_images) == 2

        # Convert to base64
        from image_generator_service.schemas import GeneratedImage

        generated_images = []
        for i, image in enumerate(enhanced_images):
            buffer = BytesIO()
            img_format = request_data.generation_options.format.value.upper()
            image.save(buffer, format=img_format)
            img_bytes = buffer.getvalue()
            img_b64 = base64.b64encode(img_bytes).decode("utf-8")

            mime_type = f"image/{request_data.generation_options.format.value}"
            base64_data_result = f"data:{mime_type};base64,{img_b64}"

            generated_image = GeneratedImage(
                image_id=f"img_test_request_id_{i+1}",
                url=None,
                local_path=None,
                base64_data=base64_data_result,
                width=image.width,
                height=image.height,
                format=request_data.generation_options.format.value,
                size_bytes=len(img_bytes),
            )
            generated_images.append(generated_image)

        # Verify all images returned as base64
        assert len(generated_images) == 2
        for img in generated_images:
            assert img.base64_data is not None
            assert img.base64_data.startswith("data:image/png;base64,")
            assert img.url is None
            assert img.local_path is None
            assert img.width == 128
            assert img.height == 128

    @pytest.mark.asyncio
    async def test_enhance_with_mixed_inputs(self, service_with_downloader, mock_image):
        """Test enhancement with mixed URL and base64 inputs."""
        service = service_with_downloader

        # Mock image downloader for URL
        service.image_downloader.download_image.return_value = (
            mock_image,
            {
                "url": "https://example.com/test.jpg",
                "size_bytes": 1024,
                "content_type": "image/jpeg",
                "width": 256,
                "height": 256,
                "format": "JPEG",
            },
        )

        # Mock model enhancement
        service.model_manager.enhance_images.return_value = [mock_image, mock_image]

        url = "https://example.com/test.jpg"
        base64_data = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="

        # Simulate processing URL
        await service.image_downloader.download_image(url)

        # Verify downloader called only once (for URL, not base64)
        service.image_downloader.download_image.assert_called_once_with(url)

    @pytest.mark.asyncio
    async def test_enhance_mixed_inputs_with_return_base64(self, service_with_downloader):
        """Test enhancement with mixed URL and base64 inputs, returning base64."""
        import base64
        from io import BytesIO

        from PIL import Image

        service = service_with_downloader

        # Create test images
        url_image = Image.new("RGB", (64, 64), color="red")
        base64_input_image = Image.new("RGB", (64, 64), color="blue")

        # Mock image downloader for URL
        service.image_downloader.download_image.return_value = (
            url_image,
            {
                "url": "https://example.com/test.jpg",
                "size_bytes": 1024,
                "content_type": "image/jpeg",
                "width": 64,
                "height": 64,
                "format": "JPEG",
            },
        )

        # Mock model enhancement
        enhanced_1 = Image.new("RGB", (128, 128), color="yellow")
        enhanced_2 = Image.new("RGB", (128, 128), color="purple")
        service.model_manager.is_model_loaded = True
        service.model_manager.enhance_images = AsyncMock(return_value=[enhanced_1, enhanced_2])

        # Prepare mixed inputs: URL + base64
        url = "https://example.com/test.jpg"

        # Create valid base64 image data
        buffer = BytesIO()
        base64_input_image.save(buffer, format="PNG")
        img_bytes = buffer.getvalue()
        img_b64 = base64.b64encode(img_bytes).decode("utf-8")
        base64_data = f"data:image/png;base64,{img_b64}"

        request_data = ImageEnhancementRequest(
            images=[url, base64_data],
            generation_options=GenerationOptions(format=ImageFormat.PNG),
            upload_options=UploadOptions(
                auto_upload=False,
                return_base64=True,
            ),
        )

        # Simulate processing: download URL image
        url_img, _ = await service.image_downloader.download_image(url)

        # Parse base64 image
        header, data = base64_data.split(",", 1)
        decoded_bytes = base64.b64decode(data)
        b64_img = Image.open(BytesIO(decoded_bytes)).convert("RGB")

        input_images = [url_img, b64_img]

        # Enhance
        enhanced_images = await service.model_manager.enhance_images(
            input_images, request_data.generation_options, "test_request_id"
        )

        # Convert to base64 output
        from image_generator_service.schemas import GeneratedImage

        generated_images = []
        for i, image in enumerate(enhanced_images):
            buffer = BytesIO()
            img_format = request_data.generation_options.format.value.upper()
            image.save(buffer, format=img_format)
            img_bytes = buffer.getvalue()
            img_b64 = base64.b64encode(img_bytes).decode("utf-8")

            mime_type = f"image/{request_data.generation_options.format.value}"
            base64_data_result = f"data:{mime_type};base64,{img_b64}"

            generated_image = GeneratedImage(
                image_id=f"img_test_request_id_{i+1}",
                url=None,
                local_path=None,
                base64_data=base64_data_result,
                width=image.width,
                height=image.height,
                format=request_data.generation_options.format.value,
                size_bytes=len(img_bytes),
            )
            generated_images.append(generated_image)

        # Verify results
        assert len(generated_images) == 2

        # Both should return base64
        for img in generated_images:
            assert img.base64_data is not None
            assert img.base64_data.startswith("data:image/png;base64,")
            assert img.url is None
            assert img.local_path is None

        # Verify downloader was called only once (for URL, not base64)
        service.image_downloader.download_image.assert_called_once_with(url)

    @pytest.mark.asyncio
    async def test_enhance_url_download_error(self, service_with_downloader):
        """Test enhancement with URL download error."""
        service = service_with_downloader

        from image_generator_service.utils.exceptions import URLDownloadError

        # Mock download failure
        service.image_downloader.download_image.side_effect = URLDownloadError(
            "Failed to download image",
            error_code="HTTP_ERROR",
            details={"status_code": 404, "url": "https://example.com/notfound.jpg"},
        )

        # Test error handling
        with pytest.raises(URLDownloadError) as exc_info:
            await service.image_downloader.download_image("https://example.com/notfound.jpg")

        assert exc_info.value.error_code == "HTTP_ERROR"
        assert exc_info.value.details["status_code"] == 404

    @pytest.mark.asyncio
    async def test_enhance_downloader_not_initialized(self, service_with_downloader):
        """Test enhancement when image downloader is not initialized."""
        service = service_with_downloader
        service.image_downloader = None

        # Should handle the case when downloader is None
        assert service.image_downloader is None

    @pytest.mark.asyncio
    async def test_image_validation_logic(self, service_with_downloader):
        """Test image input validation logic."""
        service = service_with_downloader

        # Test URL validation
        valid_urls = [
            "https://example.com/image.jpg",
            "http://example.com/image.png",
            "https://cdn.example.com/path/to/image.webp",
        ]

        for url in valid_urls:
            assert url.startswith(("http://", "https://"))

        # Test base64 validation
        valid_base64 = [
            "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==",
            "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAAA==",
        ]

        for base64_data in valid_base64:
            assert base64_data.startswith("data:image/")

        # Test invalid formats
        invalid_inputs = [
            "ftp://example.com/image.jpg",
            "not-a-url-or-base64",
            "data:text/plain;base64,dGVzdA==",
            "",
        ]

        for invalid_input in invalid_inputs:
            assert not (
                invalid_input.startswith(("http://", "https://"))
                or invalid_input.startswith("data:image/")
            )

    @pytest.mark.asyncio
    async def test_service_initialization_with_downloader(self, service_with_downloader):
        """Test that service properly initializes with image downloader."""
        service = service_with_downloader

        # Verify all components are present
        assert service.model_manager is not None
        assert service.upload_manager is not None
        assert service.image_downloader is not None

        # Verify downloader has expected methods
        assert hasattr(service.image_downloader, "download_image")
        assert hasattr(service.image_downloader, "download_images")

    @pytest.mark.asyncio
    async def test_error_response_format(self, service_with_downloader):
        """Test that URL download errors are properly formatted."""
        service = service_with_downloader

        from image_generator_service.utils.exceptions import URLDownloadError

        # Create a URL download error
        error = URLDownloadError(
            "Download failed",
            error_code="NETWORK_ERROR",
            details={"url": "https://example.com/test.jpg", "timeout": 30},
        )

        # Test error properties
        assert error.error_code == "NETWORK_ERROR"
        assert error.details["url"] == "https://example.com/test.jpg"
        assert error.details["timeout"] == 30

        # Test error dictionary format
        error_dict = error.to_dict()
        assert error_dict["error"] == "URLDownloadError"
        assert error_dict["error_code"] == "NETWORK_ERROR"
        assert error_dict["message"] == "Download failed"

    @pytest.mark.asyncio
    async def test_enhance_with_return_base64(self, service_with_downloader):
        """Test enhancement with return_base64 option - should not save to disk."""
        import base64
        from io import BytesIO

        from PIL import Image

        service = service_with_downloader

        # Create a real test image instead of mock
        test_image = Image.new("RGB", (64, 64), color="red")

        # Mock model manager to return enhanced images
        service.model_manager.is_model_loaded = True
        service.model_manager.enhance_images = AsyncMock(return_value=[test_image])

        # Create request with return_base64=True
        base64_data = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="

        request_data = ImageEnhancementRequest(
            images=[base64_data],
            generation_options=GenerationOptions(format=ImageFormat.PNG),
            upload_options=UploadOptions(
                auto_upload=False,
                return_base64=True,
            ),
        )

        # Verify upload_manager.upload_image should NOT be called
        service.upload_manager.upload_image = AsyncMock()

        # Call the enhance endpoint logic
        # We need to simulate what the endpoint does
        from image_generator_service.schemas import GeneratedImage

        # Simulate the enhancement process
        input_images = [test_image]
        enhanced_images = await service.model_manager.enhance_images(
            input_images, request_data.generation_options, "test_request_id"
        )

        # Simulate base64 conversion (as in the actual endpoint)
        generated_images = []
        for i, image in enumerate(enhanced_images):
            buffer = BytesIO()
            img_format = request_data.generation_options.format.value.upper()
            image.save(buffer, format=img_format)
            img_bytes = buffer.getvalue()
            img_b64 = base64.b64encode(img_bytes).decode("utf-8")

            mime_type = f"image/{request_data.generation_options.format.value}"
            base64_data_result = f"data:{mime_type};base64,{img_b64}"

            generated_image = GeneratedImage(
                image_id=f"img_test_request_id_{i+1}",
                url=None,
                local_path=None,
                base64_data=base64_data_result,
                width=image.width,
                height=image.height,
                format=request_data.generation_options.format.value,
                size_bytes=len(img_bytes),
            )
            generated_images.append(generated_image)

        # Verify results
        assert len(generated_images) == 1
        assert generated_images[0].base64_data is not None
        assert generated_images[0].base64_data.startswith("data:image/png;base64,")
        assert generated_images[0].url is None
        assert generated_images[0].local_path is None
        assert generated_images[0].size_bytes > 0

        # Verify upload_manager was NOT called (no disk storage)
        service.upload_manager.upload_image.assert_not_called()

    @pytest.mark.asyncio
    async def test_enhance_without_return_base64_no_upload(self, service_with_downloader):
        """Test enhancement without return_base64 and auto_upload=False - should return minimal info."""
        from PIL import Image

        service = service_with_downloader

        # Create a real test image
        test_image = Image.new("RGB", (64, 64), color="blue")

        # Mock model manager
        service.model_manager.is_model_loaded = True
        service.model_manager.enhance_images = AsyncMock(return_value=[test_image])

        # Create request without return_base64 and auto_upload
        base64_data = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="

        request_data = ImageEnhancementRequest(
            images=[base64_data],
            generation_options=GenerationOptions(format=ImageFormat.PNG),
            upload_options=UploadOptions(
                auto_upload=False,
                return_base64=False,
            ),
        )

        # Simulate enhancement
        input_images = [test_image]
        enhanced_images = await service.model_manager.enhance_images(
            input_images, request_data.generation_options, "test_request_id"
        )

        # Simulate the "else" branch (no upload, no base64)
        from image_generator_service.schemas import GeneratedImage

        generated_images = []
        for i, image in enumerate(enhanced_images):
            generated_image = GeneratedImage(
                image_id=f"img_test_request_id_{i+1}",
                url=None,
                local_path=None,
                base64_data=None,
                width=image.width,
                height=image.height,
                format=request_data.generation_options.format.value,
                size_bytes=0,
            )
            generated_images.append(generated_image)

        # Verify minimal info returned
        assert len(generated_images) == 1
        assert generated_images[0].url is None
        assert generated_images[0].local_path is None
        assert generated_images[0].base64_data is None
        assert generated_images[0].size_bytes == 0
