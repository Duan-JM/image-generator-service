#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Image Downloader for Image Generator Service

This module provides functionality to download images from HTTP URLs
with proper validation, error handling, and safety checks.

Author: Duan-JM
"""

import asyncio
import logging
from io import BytesIO
from typing import Optional, Tuple
from urllib.parse import urlparse

import httpx
from PIL import Image

from .exceptions import URLDownloadError, ValidationError


class ImageDownloader:
    """
    Image downloader class for handling HTTP URL image downloads.

    This class provides async methods to download images from HTTP URLs
    with proper validation, size limits, and error handling.
    """

    def __init__(
        self,
        max_file_size: int = 10 * 1024 * 1024,  # 10MB default
        timeout: int = 30,  # 30 seconds default
        user_agent: str = "ImageGeneratorService/1.0",
    ):
        """
        Initialize the image downloader.

        Args:
            max_file_size (int): Maximum file size in bytes
            timeout (int): Download timeout in seconds
            user_agent (str): User agent string for requests
        """
        self.max_file_size = max_file_size
        self.timeout = timeout
        self.user_agent = user_agent
        self.logger = logging.getLogger(__name__)

        # Supported image MIME types
        self.supported_mime_types = {
            "image/jpeg",
            "image/jpg",
            "image/png",
            "image/webp",
            "image/gif",
            "image/bmp",
            "image/tiff",
        }

    def validate_url(self, url: str) -> bool:
        """
        Validate if the URL is valid and uses HTTP/HTTPS protocol.

        Args:
            url (str): URL to validate

        Returns:
            bool: True if URL is valid, False otherwise

        Raises:
            ValidationError: If URL is invalid
        """
        try:
            parsed = urlparse(url)

            # Check if scheme is http or https
            if parsed.scheme.lower() not in ("http", "https"):
                raise ValidationError(
                    f"Unsupported URL scheme: {parsed.scheme}. Only HTTP and HTTPS are supported."
                )

            # Check if hostname exists
            if not parsed.netloc:
                raise ValidationError("URL must have a valid hostname")

            return True

        except Exception as e:
            if isinstance(e, ValidationError):
                raise
            raise ValidationError(f"Invalid URL format: {str(e)}")

    async def download_image(self, url: str) -> Tuple[Image.Image, dict]:
        """
        Download and validate an image from a URL.

        Args:
            url (str): URL of the image to download

        Returns:
            Tuple[Image.Image, dict]: Downloaded PIL Image and metadata

        Raises:
            URLDownloadError: If download fails
            ValidationError: If URL or image validation fails
        """
        # Validate URL first
        self.validate_url(url)

        self.logger.info(f"Starting image download from URL: {url}")

        headers = {"User-Agent": self.user_agent}

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout, follow_redirects=True, max_redirects=10
            ) as client:
                response = await client.get(url, headers=headers)

                # Check HTTP status
                if response.status_code != 200:
                    raise URLDownloadError(
                        f"HTTP {response.status_code}: Failed to download image from {url}",
                        error_code="HTTP_ERROR",
                        details={"status_code": response.status_code, "url": url},
                    )

                # Check content type
                content_type = response.headers.get("content-type", "").lower()
                if not any(mime in content_type for mime in self.supported_mime_types):
                    raise URLDownloadError(
                        f"Unsupported content type: {content_type}",
                        error_code="UNSUPPORTED_CONTENT_TYPE",
                        details={"content_type": content_type, "url": url},
                    )

                # Check content length if available
                content_length = response.headers.get("content-length")
                if content_length and int(content_length) > self.max_file_size:
                    raise URLDownloadError(
                        f"File too large: {content_length} bytes (max: {self.max_file_size})",
                        error_code="FILE_TOO_LARGE",
                        details={
                            "file_size": int(content_length),
                            "max_size": self.max_file_size,
                            "url": url,
                        },
                    )

                # Get content
                content = response.content

                if len(content) > self.max_file_size:
                    raise URLDownloadError(
                        f"File too large: {len(content)} bytes (max: {self.max_file_size})",
                        error_code="FILE_TOO_LARGE",
                        details={
                            "file_size": len(content),
                            "max_size": self.max_file_size,
                            "url": url,
                        },
                    )

                if not content:
                    raise URLDownloadError(
                        "Downloaded file is empty", error_code="EMPTY_FILE", details={"url": url}
                    )

                # Convert to PIL Image
                try:
                    image_buffer = BytesIO(content)
                    pil_image = Image.open(image_buffer)
                    pil_image = pil_image.convert("RGB")  # Ensure RGB format

                    # Validate image
                    if pil_image.size[0] == 0 or pil_image.size[1] == 0:
                        raise URLDownloadError(
                            "Invalid image dimensions",
                            error_code="INVALID_IMAGE_DIMENSIONS",
                            details={"dimensions": pil_image.size, "url": url},
                        )

                    # Prepare metadata
                    metadata = {
                        "url": url,
                        "size_bytes": len(content),
                        "content_type": content_type,
                        "width": pil_image.size[0],
                        "height": pil_image.size[1],
                        "format": pil_image.format or "Unknown",
                    }

                    self.logger.info(
                        f"Successfully downloaded image from {url}",
                        extra={
                            "size_bytes": len(content),
                            "dimensions": pil_image.size,
                            "format": pil_image.format,
                        },
                    )

                    return pil_image, metadata

                except Exception as e:
                    if isinstance(e, URLDownloadError):
                        raise
                    raise URLDownloadError(
                        f"Failed to process image: {str(e)}",
                        error_code="IMAGE_PROCESSING_ERROR",
                        details={"error": str(e), "url": url},
                    )

        except httpx.TimeoutException:
            raise URLDownloadError(
                f"Download timeout after {self.timeout} seconds",
                error_code="DOWNLOAD_TIMEOUT",
                details={"timeout": self.timeout, "url": url},
            )
        except httpx.RequestError as e:
            raise URLDownloadError(
                f"Network error downloading image: {str(e)}",
                error_code="NETWORK_ERROR",
                details={"error": str(e), "url": url},
            )
        except Exception as e:
            if isinstance(e, (URLDownloadError, ValidationError)):
                raise
            raise URLDownloadError(
                f"Unexpected error downloading image: {str(e)}",
                error_code="UNEXPECTED_ERROR",
                details={"error": str(e), "url": url},
            )

    async def download_images(self, urls: list) -> list:
        """
        Download multiple images concurrently.

        Args:
            urls (list): List of URLs to download

        Returns:
            list: List of tuples (Image, metadata) for successful downloads

        Note:
            Failed downloads will be logged but won't stop other downloads.
            Only successful downloads are returned.
        """
        if not urls:
            return []

        self.logger.info(f"Starting batch download of {len(urls)} images")

        # Create download tasks
        tasks = [self.download_image(url) for url in urls]

        # Execute downloads concurrently
        results = []
        completed_tasks = await asyncio.gather(*tasks, return_exceptions=True)

        for i, result in enumerate(completed_tasks):
            if isinstance(result, Exception):
                self.logger.error(f"Failed to download image from {urls[i]}: {str(result)}")
            else:
                results.append(result)

        self.logger.info(f"Successfully downloaded {len(results)}/{len(urls)} images")
        return results
