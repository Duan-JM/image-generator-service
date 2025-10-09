#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Image Hosting Upload Manager

This module provides image upload functionality to various hosting services,
including Imgur, SM.MS, AWS S3, and local storage.

Author: Duan-JM
"""

import asyncio
import base64
import os
import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import httpx
from PIL import Image

from .schemas import ImageHostProvider, UploadOptions
from .utils.exceptions import ConfigurationError, ImageUploadError
from .utils.logger import PerformanceTimer, setup_logger


def normalize_image_format(format_str: str) -> str:
    """Normalize image format string for PIL/Pillow compatibility."""
    format_upper = format_str.upper()
    format_mapping = {"JPG": "JPEG", "TIF": "TIFF"}
    return format_mapping.get(format_upper, format_upper)


class ImageHostingProvider(ABC):
    """
    Abstract base class for image hosting providers.
    """

    def __init__(self, config: Dict[str, Any], logger):
        """
        Initialize provider.

        Args:
            config (Dict[str, Any]): Provider configuration
            logger: Logger instance
        """
        self.config = config
        self.logger = logger

    @abstractmethod
    async def upload_image(
        self,
        image: Image.Image,
        filename: str,
        options: UploadOptions,
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Upload image to hosting service.

        Args:
            image (Image.Image): PIL image to upload
            filename (str): Desired filename
            options (UploadOptions): Upload options

        Returns:
            Tuple[str, Dict[str, Any]]: (image_url, metadata)

        Raises:
            ImageUploadError: If upload fails
        """
        pass

    def _image_to_bytes(self, image: Image.Image, format: str = "PNG") -> bytes:
        """
        Convert PIL image to bytes.

        Args:
            image (Image.Image): PIL image
            format (str): Image format

        Returns:
            bytes: Image bytes
        """
        buffer = BytesIO()
        pil_format = normalize_image_format(format)

        # Handle JPEG format: convert RGBA to RGB if needed
        if pil_format == "JPEG" and image.mode in ("RGBA", "LA", "P"):
            rgb_image = image.convert("RGB")
            rgb_image.save(buffer, format=pil_format, quality=95)
        else:
            image.save(buffer, format=pil_format)

        return buffer.getvalue()


class ImgurProvider(ImageHostingProvider):
    """
    Imgur image hosting provider.
    """

    BASE_URL = "https://api.imgur.com/3"

    async def upload_image(
        self,
        image: Image.Image,
        filename: str,
        options: UploadOptions,
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Upload image to Imgur.

        Args:
            image (Image.Image): PIL image to upload
            filename (str): Desired filename
            options (UploadOptions): Upload options

        Returns:
            Tuple[str, Dict[str, Any]]: (image_url, metadata)

        Raises:
            ImageUploadError: If upload fails
        """
        client_id = self.config.get("client_id")
        if not client_id:
            raise ConfigurationError("Imgur client ID not configured", config_key="IMGUR_CLIENT_ID")

        # Convert image to base64
        image_bytes = self._image_to_bytes(image, "PNG")
        image_b64 = base64.b64encode(image_bytes).decode("utf-8")

        # Prepare upload data
        data = {
            "image": image_b64,
            "type": "base64",
            "title": filename,
            "description": f"Generated image uploaded at {datetime.utcnow().isoformat()}",
        }

        # Add album if specified
        if options.album_id:
            data["album"] = options.album_id

        headers = {
            "Authorization": f"Client-ID {client_id}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                response = await client.post(f"{self.BASE_URL}/image", json=data, headers=headers)

                if response.status_code != 200:
                    error_data = (
                        response.json()
                        if response.headers.get("content-type", "").startswith("application/json")
                        else {}
                    )
                    raise ImageUploadError(
                        f"Imgur upload failed: {response.status_code}",
                        provider="imgur",
                        status_code=response.status_code,
                        response_data=error_data,
                    )

                result = response.json()
                if not result.get("success"):
                    raise ImageUploadError(
                        f"Imgur API error: {result.get('data', {}).get('error', 'Unknown error')}",
                        provider="imgur",
                        response_data=result,
                    )

                data = result["data"]
                metadata = {
                    "provider": "imgur",
                    "id": data.get("id"),
                    "delete_hash": data.get("deletehash"),
                    "size": data.get("size"),
                    "width": data.get("width"),
                    "height": data.get("height"),
                    "uploaded_at": datetime.utcnow().isoformat(),
                }

                return data["link"], metadata

            except httpx.TimeoutException:
                raise ImageUploadError("Imgur upload timed out", provider="imgur")
            except httpx.RequestError as e:
                raise ImageUploadError(f"Imgur upload network error: {str(e)}", provider="imgur")


class SmMsProvider(ImageHostingProvider):
    """
    SM.MS image hosting provider.
    """

    BASE_URL = "https://sm.ms/api/v2"

    async def upload_image(
        self,
        image: Image.Image,
        filename: str,
        options: UploadOptions,
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Upload image to SM.MS.

        Args:
            image (Image.Image): PIL image to upload
            filename (str): Desired filename
            options (UploadOptions): Upload options

        Returns:
            Tuple[str, Dict[str, Any]]: (image_url, metadata)

        Raises:
            ImageUploadError: If upload fails
        """
        api_key = self.config.get("api_key")

        # Convert image to bytes
        image_bytes = self._image_to_bytes(image, "PNG")

        # Prepare multipart form data
        files = {"smfile": (filename, image_bytes, "image/png")}

        headers = {}
        if api_key:
            headers["Authorization"] = api_key

        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                response = await client.post(
                    f"{self.BASE_URL}/upload", files=files, headers=headers
                )

                result = response.json()

                if not result.get("success"):
                    error_msg = result.get("message", "Unknown error")
                    if result.get("code") == "image_repeated":
                        # Image already exists, return existing URL
                        existing_url = result.get("images")
                        if existing_url:
                            metadata = {
                                "provider": "sm.ms",
                                "url": existing_url,
                                "status": "existing",
                                "uploaded_at": datetime.utcnow().isoformat(),
                            }
                            return existing_url, metadata

                    raise ImageUploadError(
                        f"SM.MS upload failed: {error_msg}",
                        provider="sm.ms",
                        status_code=response.status_code,
                        response_data=result,
                    )

                data = result["data"]
                metadata = {
                    "provider": "sm.ms",
                    "filename": data.get("filename"),
                    "storage_name": data.get("storename"),
                    "size": data.get("size"),
                    "width": data.get("width"),
                    "height": data.get("height"),
                    "hash": data.get("hash"),
                    "delete_url": data.get("delete"),
                    "uploaded_at": datetime.utcnow().isoformat(),
                }

                return data["url"], metadata

            except httpx.TimeoutException:
                raise ImageUploadError("SM.MS upload timed out", provider="sm.ms")
            except httpx.RequestError as e:
                raise ImageUploadError(f"SM.MS upload network error: {str(e)}", provider="sm.ms")


class LocalStorageProvider(ImageHostingProvider):
    """
    Local storage provider.
    """

    async def upload_image(
        self,
        image: Image.Image,
        filename: str,
        options: UploadOptions,
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Save image to local storage.

        Args:
            image (Image.Image): PIL image to upload
            filename (str): Desired filename
            options (UploadOptions): Upload options

        Returns:
            Tuple[str, Dict[str, Any]]: (local_path, metadata)
        """
        storage_path = Path(self.config.get("storage_path", "./generated_images"))
        storage_path.mkdir(parents=True, exist_ok=True)

        # Generate unique filename to avoid conflicts
        name, ext = os.path.splitext(filename)
        if not ext:
            ext = ".png"

        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        unique_filename = f"{name}_{timestamp}_{uuid.uuid4().hex[:8]}{ext}"
        file_path = storage_path / unique_filename

        # Determine format from extension
        ext_lower = ext.lower().lstrip(".")
        pil_format = normalize_image_format(ext_lower)

        # Save image with format-specific handling
        if pil_format == "JPEG" and image.mode in ("RGBA", "LA", "P"):
            # JPEG doesn't support transparency
            rgb_image = image.convert("RGB")
            rgb_image.save(file_path, format=pil_format, quality=95)
        else:
            image.save(file_path, format=pil_format)

        metadata = {
            "provider": "local",
            "filename": unique_filename,
            "size": file_path.stat().st_size,
            "width": image.width,
            "height": image.height,
            "saved_at": datetime.utcnow().isoformat(),
        }

        return str(file_path), metadata


class AwsS3Provider(ImageHostingProvider):
    """
    AWS S3 image hosting provider.
    """

    async def upload_image(
        self,
        image: Image.Image,
        filename: str,
        options: UploadOptions,
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Upload image to AWS S3.

        Args:
            image (Image.Image): PIL image to upload
            filename (str): Desired filename
            options (UploadOptions): Upload options

        Returns:
            Tuple[str, Dict[str, Any]]: (s3_url, metadata)

        Raises:
            ImageUploadError: If upload fails
            ConfigurationError: If AWS configuration is missing
        """
        try:
            import boto3
            from botocore.exceptions import ClientError, NoCredentialsError
        except ImportError:
            raise ConfigurationError(
                "AWS SDK (boto3) not installed. Install with: pip install boto3"
            )

        # Validate configuration
        required_config = ["bucket_name", "region"]
        missing_config = [key for key in required_config if not self.config.get(key)]
        if missing_config:
            raise ConfigurationError(f"Missing AWS S3 configuration: {missing_config}")

        bucket_name = self.config["bucket_name"]
        region = self.config["region"]

        try:
            # Initialize S3 client
            s3_client = boto3.client(
                "s3",
                region_name=region,
                aws_access_key_id=self.config.get("access_key_id"),
                aws_secret_access_key=self.config.get("secret_access_key"),
            )

            # Generate unique key
            timestamp = datetime.strftime("%Y/%m/%d")
            key = f"generated-images/{timestamp}/{uuid.uuid4().hex}_{filename}"

            # Convert image to bytes
            image_bytes = self._image_to_bytes(image, "PNG")

            # Upload to S3
            extra_args = {
                "ContentType": "image/png",
            }

            if options.public:
                extra_args["ACL"] = "public-read"

            s3_client.put_object(Bucket=bucket_name, Key=key, Body=image_bytes, **extra_args)

            # Generate URL
            if options.public:
                s3_url = f"https://{bucket_name}.s3.{region}.amazonaws.com/{key}"
            else:
                s3_url = s3_client.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": bucket_name, "Key": key},
                    ExpiresIn=3600 * 24 * 7,  # 7 days
                )

            metadata = {
                "provider": "aws_s3",
                "bucket": bucket_name,
                "key": key,
                "region": region,
                "size": len(image_bytes),
                "width": image.width,
                "height": image.height,
                "public": options.public,
                "uploaded_at": datetime.utcnow().isoformat(),
            }

            return s3_url, metadata

        except NoCredentialsError:
            raise ConfigurationError(
                "AWS credentials not found. Configure AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY"
            )
        except ClientError as e:
            raise ImageUploadError(
                f"AWS S3 upload failed: {str(e)}",
                provider="aws_s3",
                response_data={"error": str(e)},
            )


class ImageUploadManager:
    """
    Main image upload manager that coordinates different hosting providers.
    """

    def __init__(self, config):
        """
        Initialize upload manager.

        Args:
            config: Service configuration object
        """
        self.config = config
        self.logger = setup_logger(f"{__name__}.{self.__class__.__name__}", level=config.LOG_LEVEL)

        # Initialize providers
        self.providers = self._initialize_providers()

        self.logger.info(
            f"Initialized ImageUploadManager with providers: {list(self.providers.keys())}"
        )

    def _initialize_providers(self) -> Dict[str, ImageHostingProvider]:
        """
        Initialize all available hosting providers.

        Returns:
            Dict[str, ImageHostingProvider]: Dictionary of providers
        """
        providers = {}

        # Imgur provider
        if self.config.IMGUR_CLIENT_ID:
            providers[ImageHostProvider.IMGUR.value] = ImgurProvider(
                {"client_id": self.config.IMGUR_CLIENT_ID}, self.logger
            )

        # SM.MS provider
        providers[ImageHostProvider.SMMS.value] = SmMsProvider(
            {"api_key": self.config.SMMS_API_KEY}, self.logger  # API key is optional for SM.MS
        )

        # Local storage provider
        providers[ImageHostProvider.LOCAL.value] = LocalStorageProvider(
            {"storage_path": self.config.LOCAL_SAVE_PATH}, self.logger
        )

        # AWS S3 provider
        if self.config.AWS_BUCKET_NAME:
            providers[ImageHostProvider.AWS_S3.value] = AwsS3Provider(
                {
                    "bucket_name": self.config.AWS_BUCKET_NAME,
                    "region": self.config.AWS_REGION,
                    "access_key_id": self.config.AWS_ACCESS_KEY_ID,
                    "secret_access_key": self.config.AWS_SECRET_ACCESS_KEY,
                },
                self.logger,
            )

        return providers

    async def upload_image(
        self,
        image: Image.Image,
        filename: str,
        options: UploadOptions,
        request_id: Optional[str] = None,
    ) -> Tuple[Optional[str], Optional[str], Dict[str, Any]]:
        """
        Upload image to specified hosting provider.

        Args:
            image (Image.Image): PIL image to upload
            filename (str): Desired filename
            options (UploadOptions): Upload options
            request_id (Optional[str]): Request ID for tracking

        Returns:
            Tuple[Optional[str], Optional[str], Dict[str, Any]]: (image_url, local_path, metadata)

        Raises:
            ImageUploadError: If upload fails
            ConfigurationError: If provider is not configured
        """
        if not options.auto_upload:
            # Save locally only
            local_provider = self.providers.get(ImageHostProvider.LOCAL.value)
            if not local_provider:
                raise ConfigurationError("Local storage provider not available")

            with PerformanceTimer(self.logger, "Local image save", request_id):
                local_path, metadata = await local_provider.upload_image(image, filename, options)

            return None, local_path, metadata

        # Upload to specified provider
        provider = self.providers.get(options.provider.value)
        if not provider:
            available_providers = list(self.providers.keys())
            raise ConfigurationError(
                f"Provider {options.provider.value} not configured. "
                f"Available providers: {available_providers}"
            )

        with PerformanceTimer(self.logger, f"Image upload to {options.provider.value}", request_id):
            try:
                url, metadata = await provider.upload_image(image, filename, options)

                self.logger.info(
                    f"Successfully uploaded image to {options.provider.value}",
                    extra={
                        "request_id": request_id,
                        "provider": options.provider.value,
                        "url": url,
                        "file_name": filename,
                        "size_bytes": metadata.get("size", 0),
                    },
                )

                # Also save locally as backup if configured
                local_path = None
                if options.provider != ImageHostProvider.LOCAL:
                    try:
                        local_provider = self.providers.get(ImageHostProvider.LOCAL.value)
                        if local_provider:
                            local_path, _ = await local_provider.upload_image(
                                image, filename, options
                            )
                    except Exception as e:
                        self.logger.warning(
                            f"Failed to save local backup: {str(e)}",
                            extra={"request_id": request_id},
                        )

                return url, local_path, metadata

            except Exception as e:
                self.logger.error(
                    f"Failed to upload image to {options.provider.value}: {str(e)}",
                    extra={"request_id": request_id, "file_name": filename},
                )
                raise

    async def upload_multiple_images(
        self,
        images: list[Image.Image],
        filenames: list[str],
        options: UploadOptions,
        request_id: Optional[str] = None,
    ) -> list[Tuple[Optional[str], Optional[str], Dict[str, Any]]]:
        """
        Upload multiple images concurrently.

        Args:
            images (list[Image.Image]): List of PIL images
            filenames (list[str]): List of desired filenames
            options (UploadOptions): Upload options
            request_id (Optional[str]): Request ID for tracking

        Returns:
            list[Tuple[Optional[str], Optional[str], Dict[str, Any]]]: List of (url, local_path, metadata) tuples

        Raises:
            ImageUploadError: If any upload fails
        """
        if len(images) != len(filenames):
            raise ImageUploadError("Number of images and filenames must match")

        # Upload all images concurrently
        tasks = [
            self.upload_image(image, filename, options, request_id)
            for image, filename in zip(images, filenames)
        ]

        return await asyncio.gather(*tasks)

    def get_available_providers(self) -> list[str]:
        """
        Get list of available upload providers.

        Returns:
            list[str]: List of provider names
        """
        return list(self.providers.keys())

    def is_provider_configured(self, provider: ImageHostProvider) -> bool:
        """
        Check if a provider is properly configured.

        Args:
            provider (ImageHostProvider): Provider to check

        Returns:
            bool: True if provider is configured
        """
        return provider.value in self.providers
