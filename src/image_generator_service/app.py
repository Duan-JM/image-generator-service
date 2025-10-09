#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Image Enhancement Service Application

This module implements an Image Super-Resolution service using Sanic web framework.
The service provides RESTful API endpoints for enhancing images using SwinIR/Swin2SR
models with automatic image hosting support.

Author: Duan-JM
"""

import base64
import time
import uuid
from io import BytesIO

from PIL import Image
from sanic import HTTPResponse, Request, Sanic
from sanic.exceptions import SanicException
from sanic.response import json

from .config import Config
from .model import ImageSuperResolutionModelManager
from .schemas import (
    ErrorResponse,
    GeneratedImage,
    HealthResponse,
    ImageEnhancementRequest,
    ImageEnhancementResponse,
    ModelsListResponse,
)
from .upload import ImageUploadManager
from .utils.exceptions import (
    ImageGenerationError,
    ImageUploadError,
    ModelNotLoadedError,
    SafetyError,
    URLDownloadError,
    ValidationError,
)
from .utils.image_downloader import ImageDownloader
from .utils.logger import PerformanceTimer, RequestLogger, setup_service_logging


def normalize_image_format(format_str: str) -> str:
    """
    Normalize image format string for PIL/Pillow compatibility.

    PIL expects specific format strings (e.g., 'JPEG' not 'JPG').
    This function maps format aliases to their canonical PIL names.

    Args:
        format_str: Format string from ImageFormat enum (e.g., 'jpg', 'tif')

    Returns:
        Normalized format string for PIL (e.g., 'JPEG', 'TIFF')
    """
    format_upper = format_str.upper()

    # Map format aliases to PIL-compatible names
    format_mapping = {
        "JPG": "JPEG",
        "TIF": "TIFF",
    }

    return format_mapping.get(format_upper, format_upper)


def get_mime_type(format_str: str) -> str:
    """
    Get the MIME type for an image format.

    Args:
        format_str: Format string from ImageFormat enum

    Returns:
        MIME type string (e.g., 'image/jpeg')
    """
    # Normalize common aliases for MIME type
    format_lower = format_str.lower()
    mime_mapping = {
        "jpg": "jpeg",
        "tif": "tiff",
    }

    mime_format = mime_mapping.get(format_lower, format_lower)
    return f"image/{mime_format}"


class ImageGeneratorService:
    """
    Main Image Generator Service application class.

    This class encapsulates the Sanic application and provides methods for
    service initialization, configuration, and endpoint setup.
    """

    def __init__(self, config: Config = None, app_name: str = "ImageGeneratorService"):
        """
        Initialize Image Generator Service.

        Args:
            config (Config, optional): Configuration object. Defaults to None.
            app_name (str, optional): Name for the Sanic application. Defaults to "ImageGeneratorService".
        """
        self.config = config or Config()
        self.app = Sanic(app_name)

        # Initialize components
        self.model_manager = None
        self.upload_manager = None
        self.image_downloader = None

        # Setup logging
        self.loggers = setup_service_logging(self.config)
        self.logger = self.loggers["main"]
        self.request_logger = RequestLogger(self.loggers["requests"])

        # Service state
        self.start_time = time.time()
        self.request_count = 0
        self.generation_count = 0

        # Configure Sanic
        self._configure_app()
        self._setup_routes()
        self._setup_middleware()
        self._setup_error_handlers()

        self.logger.info(
            f"Initialized {self.__class__.__name__}",
            extra={
                "config": str(self.config),
                "device": self.config.DEVICE,
                "model_name": self.config.MODEL_NAME,
            },
        )

    def _configure_app(self):
        """Configure Sanic application settings."""
        self.app.config.update(
            {
                "REQUEST_TIMEOUT": self.config.REQUEST_TIMEOUT,
                "RESPONSE_TIMEOUT": self.config.REQUEST_TIMEOUT,
                "KEEP_ALIVE_TIMEOUT": 30,
                "REQUEST_MAX_SIZE": self.config.MAX_IMAGE_SIZE_MB * 1024 * 1024,
                "ACCESS_LOG": True,
            }
        )

    def _setup_routes(self):
        """Setup API routes."""

        @self.app.route("/", methods=["GET"])
        async def root(request: Request) -> HTTPResponse:
            """Root endpoint with basic service information."""
            return json(
                {
                    "service": "Image Generator Service",
                    "version": self.config.SERVICE_VERSION,
                    "status": "running",
                    "health": "/health",
                }
            )

        @self.app.route("/health", methods=["GET"])
        async def health_check(request: Request) -> HTTPResponse:
            """Health check endpoint."""
            try:
                memory_usage = {}
                if self.model_manager:
                    memory_usage = self.model_manager._get_memory_usage()

                health_data = HealthResponse(
                    status=(
                        "healthy"
                        if self.model_manager and self.model_manager.is_model_loaded
                        else "starting"
                    ),
                    version=self.config.SERVICE_VERSION,
                    uptime_seconds=time.time() - self.start_time,
                    model_loaded=bool(self.model_manager and self.model_manager.is_model_loaded),
                    model_name=self.config.MODEL_NAME,
                    device=str(self.config.DEVICE),
                    memory_usage=memory_usage,
                )

                return json(health_data.model_dump(), status=200)

            except Exception as e:
                self.logger.error(f"Health check failed: {str(e)}")
                error_response = ErrorResponse(
                    error="HealthCheckError", message=f"Health check failed: {str(e)}"
                )
                return json(error_response.model_dump(), status=500)

        @self.app.route("/enhance", methods=["POST"])
        async def enhance_images(request: Request) -> HTTPResponse:
            """Enhance images using super-resolution."""
            request_id = str(uuid.uuid4())

            try:
                try:
                    request_data = ImageEnhancementRequest(**request.json)
                except Exception as e:
                    raise ValidationError(f"Invalid request data: {str(e)}")

                self.request_count += 1

                # Log request start
                self.request_logger.log_generation_start(
                    request_id,
                    f"Enhance {len(request_data.images)} image(s)",
                    num_images=len(request_data.images),
                    width=None,  # Input dimensions vary
                    height=None,
                )

                generation_start = time.time()

                # Check if model is loaded
                if not self.model_manager or not self.model_manager.is_model_loaded:
                    raise ModelNotLoadedError(self.config.MODEL_NAME)

                # Parse images (base64 or URLs)
                input_images = []
                for i, img_data in enumerate(request_data.images):
                    try:
                        if img_data.startswith(("http://", "https://")):
                            # Download image from URL
                            if not self.image_downloader:
                                raise URLDownloadError(
                                    "Image downloader not initialized",
                                    error_code="DOWNLOADER_NOT_INITIALIZED",
                                )

                            pil_image, metadata = await self.image_downloader.download_image(
                                img_data
                            )
                            input_images.append(pil_image)

                            self.logger.info(
                                f"Downloaded image {i+1} from URL",
                                extra={
                                    "request_id": request_id,
                                    "url": img_data,
                                    "dimensions": (
                                        metadata.get("width", 0),
                                        metadata.get("height", 0),
                                    ),
                                    "size_bytes": metadata.get("size_bytes", 0),
                                },
                            )

                        elif img_data.startswith("data:image/"):
                            # Parse base64 image
                            header, data = img_data.split(",", 1)
                            img_bytes = base64.b64decode(data)
                            pil_image = Image.open(BytesIO(img_bytes)).convert("RGB")
                            input_images.append(pil_image)

                            self.logger.info(
                                f"Parsed base64 image {i+1}",
                                extra={
                                    "request_id": request_id,
                                    "dimensions": (pil_image.width, pil_image.height),
                                    "size_bytes": len(img_bytes),
                                },
                            )

                        else:
                            raise ValidationError(
                                f"Image {i+1} must be either a base64 data URL or HTTP/HTTPS URL",
                                error_code="INVALID_IMAGE_FORMAT",
                            )
                    except (URLDownloadError, ValidationError):
                        raise
                    except Exception as e:
                        raise ValidationError(
                            f"Failed to process image {i+1}: {str(e)}",
                            error_code="IMAGE_PROCESSING_ERROR",
                            details={"image_index": i + 1, "error": str(e)},
                        )

                # Enhance images
                with PerformanceTimer(self.logger, "Complete image enhancement", request_id):
                    enhanced_images = self.model_manager.enhance_images(
                        input_images, request_data.generation_options, request_id
                    )

                    # Process images based on options
                    generated_images = []

                    # If return_base64 is True, convert images to base64 and skip disk storage
                    if request_data.upload_options.return_base64:

                        for i, image in enumerate(enhanced_images):
                            # Convert image to base64
                            buffer = BytesIO()
                            format_value = request_data.generation_options.format.value
                            pil_format = normalize_image_format(format_value)

                            # Handle JPEG format: convert RGBA to RGB if needed
                            if pil_format == "JPEG" and image.mode in ("RGBA", "LA", "P"):
                                # JPEG doesn't support transparency
                                rgb_image = image.convert("RGB")
                                rgb_image.save(buffer, format=pil_format, quality=95)
                            else:
                                image.save(buffer, format=pil_format)

                            img_bytes = buffer.getvalue()
                            img_b64 = base64.b64encode(img_bytes).decode("utf-8")

                            # Create data URL with proper MIME type
                            mime_type = get_mime_type(format_value)
                            base64_data = f"data:{mime_type};base64,{img_b64}"

                            generated_image = GeneratedImage(
                                image_id=f"img_{request_id}_{i+1}",
                                url=None,
                                local_path=None,
                                base64_data=base64_data,
                                width=image.width,
                                height=image.height,
                                format=request_data.generation_options.format.value,
                                size_bytes=len(img_bytes),
                            )
                            generated_images.append(generated_image)

                        self.logger.info(
                            f"Converted {len(enhanced_images)} image(s) to base64",
                            extra={
                                "request_id": request_id,
                                "total_size_bytes": sum(img.size_bytes for img in generated_images),
                            },
                        )

                    # Upload images if requested
                    elif (
                        request_data.upload_options.auto_upload
                        or request_data.upload_options.provider.value == "local"
                    ):
                        for i, image in enumerate(enhanced_images):
                            filename = f"enhanced_{request_id}_{i+1}.{request_data.generation_options.format.value}"

                            url, local_path, metadata = await self.upload_manager.upload_image(
                                image, filename, request_data.upload_options, request_id
                            )

                            generated_image = GeneratedImage(
                                image_id=f"img_{request_id}_{i+1}",
                                url=url,
                                local_path=local_path,
                                base64_data=None,
                                width=image.width,
                                height=image.height,
                                format=request_data.generation_options.format.value,
                                size_bytes=metadata.get("size", 0),
                            )
                            generated_images.append(generated_image)
                    else:
                        # Return minimal image info without uploading or base64
                        for i, image in enumerate(enhanced_images):
                            generated_image = GeneratedImage(
                                image_id=f"img_{request_id}_{i+1}",
                                url=None,
                                local_path=None,
                                base64_data=None,
                                width=image.width,
                                height=image.height,
                                format=request_data.generation_options.format.value,
                                size_bytes=0,  # We don't calculate this without saving
                            )
                            generated_images.append(generated_image)

                generation_time = time.time() - generation_start
                self.generation_count += len(enhanced_images)

                # Log generation end
                self.request_logger.log_generation_end(
                    request_id,
                    success=True,
                    duration_ms=generation_time * 1000,
                    num_images=len(enhanced_images),
                )

                # Prepare response
                response_data = ImageEnhancementResponse(
                    enhanced_images=generated_images,
                    processing_time_ms=generation_time * 1000,
                    model_info={
                        "model_name": self.config.MODEL_NAME,
                        "device": str(self.config.DEVICE),
                    },
                    request_id=request_id,
                )

                return json(response_data.model_dump(), status=200)

            except ValidationError as e:
                self.logger.warning(f"Validation error: {str(e)}", extra={"request_id": request_id})
                error_response = ErrorResponse(
                    error="ValidationError",
                    message=str(e),
                    details=e.details,
                    request_id=request_id,
                )
                return json(error_response.model_dump(), status=400)

            except ModelNotLoadedError as e:
                self.logger.error(f"Model not loaded: {str(e)}", extra={"request_id": request_id})
                error_response = ErrorResponse(
                    error="ModelNotLoadedError",
                    message=str(e),
                    details=e.details,
                    request_id=request_id,
                )
                return json(error_response.model_dump(), status=503)

            except SafetyError as e:
                self.logger.warning(
                    f"Safety check failed: {str(e)}", extra={"request_id": request_id}
                )
                error_response = ErrorResponse(
                    error="SafetyError", message=str(e), details=e.details, request_id=request_id
                )
                return json(error_response.model_dump(), status=400)

            except ImageGenerationError as e:
                self.logger.error(
                    f"Image generation failed: {str(e)}", extra={"request_id": request_id}
                )
                self.request_logger.log_generation_end(
                    request_id, success=False, duration_ms=(time.time() - generation_start) * 1000
                )
                error_response = ErrorResponse(
                    error="ImageGenerationError",
                    message=str(e),
                    details=e.details,
                    request_id=request_id,
                )
                return json(error_response.model_dump(), status=500)

            except URLDownloadError as e:
                self.logger.error(
                    f"URL download failed: {str(e)}", extra={"request_id": request_id}
                )
                error_response = ErrorResponse(
                    error="URLDownloadError",
                    message=str(e),
                    details=e.details,
                    request_id=request_id,
                )
                return json(error_response.model_dump(), status=400)

            except ImageUploadError as e:
                self.logger.error(
                    f"Image upload failed: {str(e)}", extra={"request_id": request_id}
                )
                error_response = ErrorResponse(
                    error="ImageUploadError",
                    message=str(e),
                    details=e.details,
                    request_id=request_id,
                )
                return json(error_response.model_dump(), status=500)

            except Exception as e:
                self.logger.error(
                    f"Unexpected error: {str(e)}", extra={"request_id": request_id}, exc_info=True
                )
                error_response = ErrorResponse(
                    error="InternalServerError",
                    message="An unexpected error occurred",
                    details={"error": str(e)},
                    request_id=request_id,
                )
                return json(error_response.model_dump(), status=500)

        @self.app.route("/models", methods=["GET"])
        async def list_models(request: Request) -> HTTPResponse:
            """List available models."""
            try:
                available_models = []
                current_model = self.config.MODEL_NAME

                if self.model_manager:
                    available_models = self.model_manager.get_available_models()

                response_data = ModelsListResponse(
                    models=available_models,
                    current_model=current_model,
                    total_count=len(available_models),
                )

                return json(response_data.model_dump(), status=200)

            except Exception as e:
                self.logger.error(f"Failed to list models: {str(e)}")
                error_response = ErrorResponse(
                    error="ModelsListError", message=f"Failed to list models: {str(e)}"
                )
                return json(error_response.model_dump(), status=500)

        @self.app.route("/stats", methods=["GET"])
        async def get_stats(request: Request) -> HTTPResponse:
            """Get service statistics."""
            try:
                uptime = time.time() - self.start_time
                memory_usage = {}

                if self.model_manager:
                    memory_usage = self.model_manager._get_memory_usage()
                    model_info = self.model_manager.get_model_info()
                else:
                    model_info = {}

                stats = {
                    "uptime_seconds": uptime,
                    "request_count": self.request_count,
                    "generation_count": self.generation_count,
                    "memory_usage": memory_usage,
                    "model_info": model_info,
                    "available_providers": [],
                }

                if self.upload_manager:
                    stats["available_providers"] = self.upload_manager.get_available_providers()

                return json(stats, status=200)

            except Exception as e:
                self.logger.error(f"Failed to get stats: {str(e)}")
                error_response = ErrorResponse(
                    error="StatsError", message=f"Failed to get stats: {str(e)}"
                )
                return json(error_response.model_dump(), status=500)

    def _setup_middleware(self):
        """Setup middleware for request/response processing."""

        @self.app.middleware("request")
        async def log_request_start(request: Request):
            """Log request start and add request ID."""
            request.ctx.request_id = str(uuid.uuid4())
            request.ctx.start_time = time.time()

            self.request_logger.log_request_start(
                request.ctx.request_id,
                request.method,
                request.path,
                user_agent=request.headers.get("user-agent", ""),
                client_ip=request.ip,
            )

        @self.app.middleware("response")
        async def log_request_end(request: Request, response: HTTPResponse):
            """Log request end."""
            if hasattr(request.ctx, "request_id") and hasattr(request.ctx, "start_time"):
                duration_ms = (time.time() - request.ctx.start_time) * 1000

                self.request_logger.log_request_end(
                    request.ctx.request_id,
                    response.status,
                    duration_ms,
                    response_size=len(response.body) if response.body else 0,
                )

        @self.app.middleware("response")
        async def add_cors_headers(request: Request, response: HTTPResponse):
            """Add CORS headers."""
            response.headers.update(
                {
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                    "Access-Control-Allow-Headers": "Content-Type, Authorization",
                }
            )

    def _setup_error_handlers(self):
        """Setup global error handlers."""

        @self.app.exception(SanicException)
        async def handle_sanic_exception(request: Request, exception: SanicException):
            """Handle Sanic exceptions."""
            request_id = getattr(request.ctx, "request_id", "unknown")

            self.logger.warning(
                f"Sanic exception: {exception}",
                extra={"request_id": request_id, "status_code": exception.status_code},
            )

            error_response = ErrorResponse(
                error="SanicError",
                message=str(exception),
                details={"status_code": exception.status_code},
                request_id=request_id,
            )

            return json(error_response.model_dump(), status=exception.status_code)

        @self.app.exception(Exception)
        async def handle_unexpected_exception(request: Request, exception: Exception):
            """Handle unexpected exceptions."""
            request_id = getattr(request.ctx, "request_id", "unknown")

            self.logger.error(
                f"Unexpected exception: {exception}",
                extra={"request_id": request_id},
                exc_info=True,
            )

            error_response = ErrorResponse(
                error="InternalServerError",
                message="An unexpected error occurred",
                details={"error": str(exception)},
                request_id=request_id,
            )

            return json(error_response.model_dump(), status=500)

    def initialize(self):
        """
        Initialize the service components.

        This should be called before starting the server.
        """
        self.logger.info("Initializing Image Generator Service...")

        try:
            # Initialize model manager
            self.model_manager = ImageSuperResolutionModelManager(
                model_name=self.config.MODEL_NAME,
                device=self.config.DEVICE,
                cache_dir=self.config.MODEL_CACHE_DIR,
            )

            # Initialize upload manager
            self.upload_manager = ImageUploadManager(self.config)

            # Initialize image downloader
            self.image_downloader = ImageDownloader(
                max_file_size=self.config.MAX_IMAGE_SIZE_MB * 1024 * 1024,
                timeout=30,  # 30 seconds timeout
                user_agent=f"ImageGeneratorService/{self.config.SERVICE_VERSION}",
            )

            # Load the model
            self.model_manager.load_model()

            self.logger.info("Service initialization completed successfully")

        except Exception as e:
            self.logger.error(f"Service initialization failed: {str(e)}", exc_info=True)
            raise

    def cleanup(self):
        """
        Cleanup service resources.

        This should be called when shutting down the server.
        """
        self.logger.info("Cleaning up Image Generator Service...")

        try:
            if self.model_manager:
                self.model_manager.cleanup()

            self.logger.info("Service cleanup completed")

        except Exception as e:
            self.logger.error(f"Service cleanup failed: {str(e)}", exc_info=True)

    def run(
        self, host: str = None, port: int = None, workers: int = None, debug: bool = None, **kwargs
    ):
        """
        Run the service.

        Args:
            host (str, optional): Host to bind to
            port (int, optional): Port to bind to
            workers (int, optional): Number of worker processes
            debug (bool, optional): Enable debug mode
            **kwargs: Additional arguments passed to Sanic.run()
        """
        # Use config values as defaults
        host = host or self.config.HOST
        port = port or self.config.PORT
        workers = workers or self.config.WORKERS
        debug = debug if debug is not None else self.config.DEBUG

        # Setup startup and shutdown handlers
        @self.app.before_server_start
        def setup_service(app, loop):
            """Initialize service before starting server."""
            self.initialize()

        @self.app.after_server_stop
        def cleanup_service(app, loop):
            """Cleanup service after stopping server."""
            self.cleanup()

        self.logger.info(
            f"Starting Image Generator Service on {host}:{port} "
            f"with {workers} worker(s) (debug={debug})"
        )

        # Run the application
        self.app.run(host=host, port=port, workers=workers, debug=debug, access_log=True, **kwargs)
