#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests for ImageDownloader utility.
"""

import asyncio
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from PIL import Image

from image_generator_service.utils.exceptions import URLDownloadError, ValidationError
from image_generator_service.utils.image_downloader import ImageDownloader


class TestImageDownloader:
    """Test cases for ImageDownloader class."""

    def setup_method(self):
        """Setup test fixtures."""
        self.downloader = ImageDownloader(
            max_file_size=1024 * 1024, timeout=30, user_agent="TestAgent/1.0"  # 1MB for testing
        )

    def test_init(self):
        """Test ImageDownloader initialization."""
        assert self.downloader.max_file_size == 1024 * 1024
        assert self.downloader.timeout == 30
        assert self.downloader.user_agent == "TestAgent/1.0"
        assert len(self.downloader.supported_mime_types) > 0

    def test_validate_url_valid_http(self):
        """Test URL validation with valid HTTP URL."""
        url = "http://example.com/image.jpg"
        assert self.downloader.validate_url(url) is True

    def test_validate_url_valid_https(self):
        """Test URL validation with valid HTTPS URL."""
        url = "https://example.com/image.png"
        assert self.downloader.validate_url(url) is True

    def test_validate_url_invalid_scheme(self):
        """Test URL validation with invalid scheme."""
        url = "ftp://example.com/image.jpg"
        with pytest.raises(ValidationError) as exc_info:
            self.downloader.validate_url(url)
        assert "INVALID_URL_SCHEME" in str(exc_info.value) or "Unsupported URL scheme" in str(
            exc_info.value
        )

    def test_validate_url_no_hostname(self):
        """Test URL validation without hostname."""
        url = "http:///image.jpg"
        with pytest.raises(ValidationError) as exc_info:
            self.downloader.validate_url(url)
        assert "INVALID_URL_HOSTNAME" in str(exc_info.value) or "valid hostname" in str(
            exc_info.value
        )

    def test_validate_url_invalid_format(self):
        """Test URL validation with invalid format."""
        url = "not-a-url"
        with pytest.raises(ValidationError) as exc_info:
            self.downloader.validate_url(url)
        # For "not-a-url", urlparse treats it as path with empty scheme
        # So it should trigger the "Unsupported URL scheme" error
        assert "Unsupported URL scheme" in str(exc_info.value) or "Invalid URL format" in str(
            exc_info.value
        )

    @pytest.mark.asyncio
    async def test_download_image_success(self):
        """Test successful image download."""
        url = "https://example.com/test.jpg"

        # Create a small test image
        test_image = Image.new("RGB", (10, 10), color="red")
        img_buffer = BytesIO()
        test_image.save(img_buffer, format="JPEG")
        test_content = img_buffer.getvalue()

        # Mock httpx response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {
            "content-type": "image/jpeg",
            "content-length": str(len(test_content)),
        }
        mock_response.content = test_content

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.return_value = mock_response

            result_image, metadata = await self.downloader.download_image(url)

            assert isinstance(result_image, Image.Image)
            assert result_image.size == (10, 10)
            assert metadata["url"] == url
            assert metadata["content_type"] == "image/jpeg"
            assert metadata["size_bytes"] == len(test_content)

    @pytest.mark.asyncio
    async def test_download_image_http_error(self):
        """Test image download with HTTP error."""
        url = "https://example.com/notfound.jpg"

        mock_response = MagicMock()
        mock_response.status_code = 404

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.return_value = mock_response

            with pytest.raises(URLDownloadError) as exc_info:
                await self.downloader.download_image(url)

            assert exc_info.value.error_code == "HTTP_ERROR"
            assert "404" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_download_image_unsupported_content_type(self):
        """Test image download with unsupported content type."""
        url = "https://example.com/file.txt"

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "text/plain"}

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.return_value = mock_response

            with pytest.raises(URLDownloadError) as exc_info:
                await self.downloader.download_image(url)

            assert exc_info.value.error_code == "UNSUPPORTED_CONTENT_TYPE"

    @pytest.mark.asyncio
    async def test_download_image_file_too_large_header(self):
        """Test image download with file too large (from header)."""
        url = "https://example.com/large.jpg"

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {
            "content-type": "image/jpeg",
            "content-length": str(self.downloader.max_file_size + 1),
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.return_value = mock_response

            with pytest.raises(URLDownloadError) as exc_info:
                await self.downloader.download_image(url)

            assert exc_info.value.error_code == "FILE_TOO_LARGE"

    @pytest.mark.asyncio
    async def test_download_image_file_too_large_content(self):
        """Test image download with file too large (from content)."""
        url = "https://example.com/large.jpg"

        # Create content larger than max_file_size
        large_content = b"x" * (self.downloader.max_file_size + 1)

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "image/jpeg"}
        mock_response.content = large_content

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.return_value = mock_response

            with pytest.raises(URLDownloadError) as exc_info:
                await self.downloader.download_image(url)

            assert exc_info.value.error_code == "FILE_TOO_LARGE"

    @pytest.mark.asyncio
    async def test_download_image_empty_file(self):
        """Test image download with empty file."""
        url = "https://example.com/empty.jpg"

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "image/jpeg"}
        mock_response.content = b""

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.return_value = mock_response

            with pytest.raises(URLDownloadError) as exc_info:
                await self.downloader.download_image(url)

            assert exc_info.value.error_code == "EMPTY_FILE"

    @pytest.mark.asyncio
    async def test_download_image_invalid_image_data(self):
        """Test image download with invalid image data."""
        url = "https://example.com/invalid.jpg"

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "image/jpeg"}
        mock_response.content = b"invalid image data"

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.return_value = mock_response

            with pytest.raises(URLDownloadError) as exc_info:
                await self.downloader.download_image(url)

            assert exc_info.value.error_code == "IMAGE_PROCESSING_ERROR"

    @pytest.mark.asyncio
    async def test_download_image_network_error(self):
        """Test image download with network error."""
        url = "https://example.com/test.jpg"

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.side_effect = httpx.RequestError(
                "Network error"
            )

            with pytest.raises(URLDownloadError) as exc_info:
                await self.downloader.download_image(url)

            assert exc_info.value.error_code == "NETWORK_ERROR"

    @pytest.mark.asyncio
    async def test_download_image_timeout(self):
        """Test image download with timeout."""
        url = "https://example.com/test.jpg"

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.side_effect = (
                httpx.TimeoutException("Timeout")
            )

            with pytest.raises(URLDownloadError) as exc_info:
                await self.downloader.download_image(url)

            assert exc_info.value.error_code == "DOWNLOAD_TIMEOUT"

    @pytest.mark.asyncio
    async def test_download_images_multiple_success(self):
        """Test downloading multiple images successfully."""
        urls = ["https://example.com/image1.jpg", "https://example.com/image2.png"]

        # Create test images
        test_image = Image.new("RGB", (5, 5), color="blue")
        img_buffer = BytesIO()
        test_image.save(img_buffer, format="JPEG")
        test_content = img_buffer.getvalue()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "image/jpeg"}
        mock_response.content = test_content

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.return_value = mock_response

            results = await self.downloader.download_images(urls)

            assert len(results) == 2
            for result_image, metadata in results:
                assert isinstance(result_image, Image.Image)
                assert metadata["url"] in urls

    @pytest.mark.asyncio
    async def test_download_images_partial_failure(self):
        """Test downloading multiple images with partial failure."""
        urls = ["https://example.com/good.jpg", "https://example.com/bad.jpg"]

        # Create test image for successful download
        test_image = Image.new("RGB", (5, 5), color="green")
        img_buffer = BytesIO()
        test_image.save(img_buffer, format="JPEG")
        test_content = img_buffer.getvalue()

        def mock_get(url, **kwargs):
            if "good.jpg" in url:
                response = MagicMock()
                response.status_code = 200
                response.headers = {"content-type": "image/jpeg"}
                response.content = test_content
                return response
            else:
                response = MagicMock()
                response.status_code = 404
                return response

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.side_effect = mock_get

            results = await self.downloader.download_images(urls)

            # Should only have one successful result
            assert len(results) == 1
            result_image, metadata = results[0]
            assert isinstance(result_image, Image.Image)
            assert "good.jpg" in metadata["url"]

    @pytest.mark.asyncio
    async def test_download_images_empty_list(self):
        """Test downloading from empty URL list."""
        results = await self.downloader.download_images([])
        assert results == []

    def test_supported_mime_types(self):
        """Test that all expected MIME types are supported."""
        expected_types = {
            "image/jpeg",
            "image/jpg",
            "image/png",
            "image/webp",
            "image/gif",
            "image/bmp",
            "image/tiff",
        }

        assert expected_types.issubset(self.downloader.supported_mime_types)
