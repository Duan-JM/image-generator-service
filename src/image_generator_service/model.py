#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Image Super-Resolution Model Manager

This module provides a comprehensive image super-resolution model management system
using SwinIR and other transformer-based models. It handles model loading, image processing,
and resource management with proper error handling and logging capabilities.

Author: Your Name
Date: 2025年9月29日
Version: 1.0.0
"""

import asyncio
import gc
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForImageToImage

from .schemas import GenerationOptions
from .utils.exceptions import (
    ImageGenerationError,
    ModelLoadError,
    ModelNotLoadedError,
    ResourceError,
)
from .utils.logger import PerformanceTimer, setup_logger


class ImageSuperResolutionModelManager:
    """
    Image Super-Resolution Model Manager.

    This class manages the lifecycle of image-to-image transformer models (like SwinIR),
    including loading, image processing, and resource cleanup. It provides both synchronous
    and asynchronous interfaces for model operations.

    Attributes:
        model_name (str): Name of the super-resolution model to use
        device (Union[int, str]): Device to run the model on (GPU/CPU/MPS)
        processor (AutoImageProcessor): Image processor for the model
        model (AutoModelForImageToImage): The loaded model
        is_model_loaded (bool): Flag indicating if model is loaded
    """

    # Default model configuration - popular SwinIR and super-resolution models
    DEFAULT_MODELS = {
        "swin2sr-lightweight-x2": "caidas/swin2SR-lightweight-x2-64",
        "swin2sr-lightweight-x4": "caidas/swin2SR-lightweight-x4-64",
        "swin2sr-realworld-x4": "caidas/swin2SR-realworld-sr-x4-64-bsrgan-psnr",
        "swinir-real-x4": "lemonaddie/SwinIR_real_sr_x4_plus",
        "esrgan-x4": "ai-forever/Real-ESRGAN",
    }

    def __init__(
        self,
        model_name: str = "caidas/swin2SR-lightweight-x2-64",
        device: Union[int, str] = "auto",
        cache_dir: str = "./models",
        batch_size: Optional[int] = None,
        enable_memory_efficient_attention: bool = True,
    ):
        """
        Initialize Image Super-Resolution Model Manager.

        Args:
            model_name (str): Name or path of the super-resolution model
            device (Union[int, str]): Device to run model on
            cache_dir (str): Directory to cache models
            batch_size (Optional[int]): Batch size for processing (auto-selected if None)
            enable_memory_efficient_attention (bool): Whether to use memory efficient attention
        """
        self.model_name = model_name
        self.device = self._resolve_device(device)
        self.cache_dir = Path(cache_dir)
        self.batch_size = batch_size
        self.enable_memory_efficient_attention = enable_memory_efficient_attention

        # Initialize components
        self.processor: Optional[AutoImageProcessor] = None
        self.model: Optional[AutoModelForImageToImage] = None
        self.is_model_loaded = False
        self.model_load_time = None
        self.generation_count = 0

        # Auto-select batch size based on device if not specified
        if self.batch_size is None:
            if self.device.startswith("cuda"):
                self.batch_size = 8
            elif self.device == "mps":
                self.batch_size = 2
            else:
                self.batch_size = 1

        # Setup logging
        self.logger = setup_logger(
            f"{__name__}.{self.__class__.__name__}", level=os.getenv("LOG_LEVEL", "INFO")
        )

        # Thread pool for CPU-bound operations
        self.executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="SRImageGen")

        # Create cache directory
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.logger.info(
            "Initialized ImageSuperResolutionModelManager",
            extra={
                "model_name": self.model_name,
                "device": str(self.device),
                "cache_dir": str(self.cache_dir),
                "batch_size": self.batch_size,
            },
        )

    def _resolve_device(self, device: Union[int, str]) -> str:
        """
        Resolve device configuration for PyTorch.

        Args:
            device (Union[int, str]): Device specification

        Returns:
            str: Resolved device string
        """
        if device == "auto":
            if torch.cuda.is_available():
                return "cuda"
            elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                return "mps"
            else:
                return "cpu"
        elif isinstance(device, int):
            return f"cuda:{device}"
        else:
            return str(device)

    async def load_model(self) -> None:
        """
        Load the super-resolution model asynchronously.

        Raises:
            ModelLoadError: If model loading fails
            ResourceError: If insufficient resources available
        """
        if self.is_model_loaded:
            self.logger.info("Model is already loaded")
            return

        with PerformanceTimer(self.logger, f"Loading model {self.model_name}"):
            try:
                # Check available memory before loading
                self._check_available_memory()

                # Load model in thread pool to avoid blocking
                loop = asyncio.get_event_loop()
                self.processor, self.model = await loop.run_in_executor(
                    self.executor, self._load_model_sync
                )

                # Apply optimizations
                self._apply_optimizations()

                self.is_model_loaded = True
                self.model_load_time = time.time()
                self.generation_count = 0

                self.logger.info(
                    f"Successfully loaded model {self.model_name}",
                    extra={
                        "device": str(self.device),
                        "memory_usage": self._get_memory_usage(),
                    },
                )

            except Exception as e:
                self.logger.error(f"Failed to load model {self.model_name}: {str(e)}")
                self.processor = None
                self.model = None
                self.is_model_loaded = False
                raise ModelLoadError(self.model_name, str(e))

    def _load_model_sync(self) -> Tuple[AutoImageProcessor, AutoModelForImageToImage]:
        """
        Synchronously load the super-resolution model and processor.

        Returns:
            Tuple[AutoImageProcessor, AutoModelForImageToImage]: Loaded processor and model

        Raises:
            Exception: If loading fails
        """
        # Load processor
        processor = AutoImageProcessor.from_pretrained(self.model_name, cache_dir=self.cache_dir)

        # Load model
        model = AutoModelForImageToImage.from_pretrained(
            self.model_name,
            torch_dtype=torch.float16 if self.device != "cpu" else torch.float32,
            cache_dir=self.cache_dir,
        )

        # Move model to device
        model = model.to(self.device)
        model.eval()  # Set to evaluation mode

        return processor, model

    def _apply_optimizations(self) -> None:
        """
        Apply memory and performance optimizations to the model.
        """
        if self.model is None:
            return

        try:
            # Enable memory efficient attention if available
            if self.enable_memory_efficient_attention and hasattr(
                self.model.config, "use_memory_efficient_attention"
            ):
                self.model.config.use_memory_efficient_attention = True
                self.logger.info("Enabled memory efficient attention")

            # Enable gradient checkpointing for memory efficiency during training (not needed for inference)
            # Set model to use optimized inference
            if hasattr(self.model, "set_use_memory_efficient_attention_xformers"):
                try:
                    self.model.set_use_memory_efficient_attention_xformers(True)
                    self.logger.info("Enabled xFormers memory efficient attention")
                except Exception as e:
                    self.logger.warning(f"Could not enable xFormers: {e}")

        except Exception as e:
            self.logger.warning(f"Could not apply all optimizations: {e}")

    def _check_available_memory(self) -> None:
        """
        Check if sufficient memory is available for model loading.

        Raises:
            ResourceError: If insufficient memory available
        """
        if self.device.startswith("cuda"):
            try:
                memory_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
                # Super-resolution models typically need less memory than diffusion models
                min_memory = 2.0  # 2GB minimum for SR models
                if memory_gb < min_memory:
                    raise ResourceError(
                        f"Insufficient GPU memory: {memory_gb:.1f}GB available, {min_memory}GB+ required",
                        resource_type="gpu_memory",
                        available=memory_gb,
                        required=min_memory,
                    )
            except Exception as e:
                self.logger.warning(f"Could not check GPU memory: {e}")

    def _get_memory_usage(self) -> Dict[str, float]:
        """
        Get current memory usage information.

        Returns:
            Dict[str, float]: Memory usage statistics
        """
        usage = {}

        try:
            if self.device.startswith("cuda") and torch.cuda.is_available():
                usage["gpu_memory_allocated"] = torch.cuda.memory_allocated() / 1e9
                usage["gpu_memory_cached"] = torch.cuda.memory_reserved() / 1e9
        except Exception as e:
            self.logger.warning(f"Could not get GPU memory usage: {e}")

        try:
            import psutil

            process = psutil.Process()
            usage["cpu_memory_percent"] = process.memory_percent()
            usage["cpu_memory_mb"] = process.memory_info().rss / 1e6
        except Exception as e:
            self.logger.warning(f"Could not get CPU memory usage: {e}")

        return usage

    async def enhance_images(
        self,
        images: List[Image.Image],
        options: GenerationOptions,
        request_id: Optional[str] = None,
    ) -> List[Image.Image]:
        """
        Enhance images using super-resolution asynchronously.

        Args:
            images (List[Image.Image]): Input images to enhance
            options (GenerationOptions): Processing parameters
            request_id (Optional[str]): Request ID for tracking

        Returns:
            List[Image.Image]: List of enhanced images

        Raises:
            ModelNotLoadedError: If model is not loaded
            ImageGenerationError: If enhancement fails
        """
        if not self.is_model_loaded or self.model is None or self.processor is None:
            raise ModelNotLoadedError(self.model_name)

        request_id = request_id or str(uuid.uuid4())

        with PerformanceTimer(self.logger, "Image enhancement", request_id):
            try:
                # Pre-processing validation
                self._validate_enhancement_request(images, options)

                # Process images in thread pool
                loop = asyncio.get_event_loop()
                enhanced_images = await loop.run_in_executor(
                    self.executor,
                    self._enhance_images_sync,
                    images,
                    options,
                )

                # Post-processing
                self.generation_count += len(enhanced_images)

                self.logger.info(
                    f"Enhanced {len(enhanced_images)} images",
                    extra={
                        "request_id": request_id,
                        "num_images": len(enhanced_images),
                        "batch_size": self.batch_size,
                        "memory_usage": self._get_memory_usage(),
                    },
                )

                return enhanced_images

            except Exception as e:
                self.logger.error(
                    f"Image enhancement failed: {str(e)}",
                    extra={"request_id": request_id, "num_images": len(images)},
                )
                raise ImageGenerationError(f"Enhancement failed: {str(e)}")

    def _enhance_images_sync(
        self,
        images: List[Image.Image],
        options: GenerationOptions,
    ) -> List[Image.Image]:
        """
        Synchronously enhance images using super-resolution.

        Args:
            images (List[Image.Image]): Input images
            options (GenerationOptions): Processing parameters

        Returns:
            List[Image.Image]: Enhanced images
        """
        enhanced_images = []

        # Process images in batches for better memory efficiency
        for i in range(0, len(images), self.batch_size):
            batch_images = images[i : i + self.batch_size]

            # Convert images to RGB if needed
            rgb_images = [img.convert("RGB") for img in batch_images]

            # Process batch with the model
            with torch.inference_mode():
                # Use processor to prepare inputs
                inputs = self.processor(images=rgb_images, return_tensors="pt").pixel_values.to(
                    device=self.device,
                    dtype=next(self.model.parameters()).dtype,  # Match model's dtype
                )

                try:
                    # Run the model
                    outputs = self.model(pixel_values=inputs)

                    # Extract reconstruction
                    recon = getattr(outputs, "reconstruction", None)
                    if recon is None:
                        # Fallback to outputs itself if reconstruction not available
                        if isinstance(outputs, torch.Tensor):
                            recon = outputs
                        else:
                            raise ImageGenerationError("Model output format not recognized")

                    # Convert tensor to numpy and then to PIL images
                    recon = recon.detach().cpu().clamp_(0, 1).numpy()

                    # Process each image in the batch
                    for j in range(recon.shape[0]):
                        # Convert from (C, H, W) to (H, W, C)
                        img_array = np.moveaxis(recon[j], 0, -1)
                        # Convert to uint8 PIL Image
                        enhanced_img = Image.fromarray((img_array * 255.0).round().astype(np.uint8))
                        enhanced_images.append(enhanced_img)

                except Exception as e:
                    self.logger.error(
                        f"Model processing failed for batch {i//self.batch_size + 1}: {e}"
                    )
                    # In case of failure, return original images for this batch
                    enhanced_images.extend(batch_images)
                finally:
                    # Clean up GPU memory
                    if self.device.startswith("cuda"):
                        try:
                            torch.cuda.empty_cache()
                        except Exception:
                            pass

        return enhanced_images

    def _validate_enhancement_request(
        self, images: List[Image.Image], options: GenerationOptions
    ) -> None:
        """
        Validate image enhancement request parameters.

        Args:
            images (List[Image.Image]): Input images
            options (GenerationOptions): Enhancement options

        Raises:
            ImageGenerationError: If validation fails
        """
        if not images:
            raise ImageGenerationError("No images provided for enhancement")

        if len(images) > 100:  # Reasonable batch limit
            raise ImageGenerationError(
                f"Too many images: {len(images)}. Maximum 100 images per request."
            )

        # Check individual image sizes
        for i, img in enumerate(images):
            width, height = img.size
            total_pixels = width * height

            # Check for extremely large images that might cause memory issues
            if total_pixels > 4096 * 4096:  # 16MP limit
                raise ImageGenerationError(
                    f"Image {i+1} too large: {width}x{height} ({total_pixels:,} pixels). "
                    f"Maximum size is 4096x4096 pixels."
                )

        # Check device memory for large batches
        if self.device.startswith("cuda") and len(images) > 10:
            try:
                available_memory = torch.cuda.get_device_properties(0).total_memory
                # Rough estimate: each image uses about width*height*4 bytes for processing
                total_pixels = sum(img.size[0] * img.size[1] for img in images)
                estimated_memory = total_pixels * 4 * 4  # Conservative estimate with overhead

                if estimated_memory > available_memory * 0.7:  # Use 70% as threshold
                    raise ImageGenerationError(
                        "Batch too large for available GPU memory. "
                        "Consider reducing the number of images or their size."
                    )
            except Exception:
                pass  # Skip check if can't determine memory

    async def unload_model(self) -> None:
        """
        Unload the model to free memory.
        """
        if not self.is_model_loaded:
            self.logger.info("Model is not loaded")
            return

        with PerformanceTimer(self.logger, "Unloading model"):
            try:
                # Clear model and processor
                if self.model is not None:
                    del self.model
                    self.model = None

                if self.processor is not None:
                    del self.processor
                    self.processor = None

                # Clear GPU cache if available
                if self.device != "cpu":
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                    elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                        torch.mps.empty_cache()

                # Force garbage collection
                gc.collect()

                self.is_model_loaded = False
                self.model_load_time = None

                self.logger.info(
                    f"Successfully unloaded model {self.model_name}",
                    extra={"memory_usage": self._get_memory_usage()},
                )

            except Exception as e:
                self.logger.error(f"Error unloading model: {str(e)}")

    async def reload_model(self) -> None:
        """
        Reload the model (useful for switching configurations).
        """
        await self.unload_model()
        await self.load_model()

    async def switch_model(self, new_model_name: str) -> None:
        """
        Switch to a different model.

        Args:
            new_model_name (str): Name of the new model to load

        Raises:
            ModelLoadError: If new model fails to load
        """
        if new_model_name == self.model_name and self.is_model_loaded:
            self.logger.info(f"Model {new_model_name} is already loaded")
            return

        old_model = self.model_name
        self.model_name = new_model_name

        try:
            await self.unload_model()
            await self.load_model()
            self.logger.info(f"Successfully switched from {old_model} to {new_model_name}")
        except Exception as e:
            self.model_name = old_model  # Revert on failure
            raise ModelLoadError(new_model_name, f"Model switch failed: {str(e)}")

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the current model.

        Returns:
            Dict[str, Any]: Model information
        """
        return {
            "model_name": self.model_name,
            "is_loaded": self.is_model_loaded,
            "device": str(self.device),
            "load_time": self.model_load_time,
            "generation_count": self.generation_count,
            "batch_size": self.batch_size,
            "memory_usage": self._get_memory_usage() if self.is_model_loaded else {},
            "available_models": list(self.DEFAULT_MODELS.keys()),
        }

    def get_available_models(self) -> List[str]:
        """
        Get list of available models.

        Returns:
            List[str]: List of model names
        """
        return list(self.DEFAULT_MODELS.keys())

    async def cleanup(self) -> None:
        """
        Clean up resources.
        """
        await self.unload_model()

        if self.executor:
            self.executor.shutdown(wait=True)

        self.logger.info("Cleaned up ImageSuperResolutionModelManager resources")

    def __del__(self):
        """
        Destructor to ensure cleanup.
        """
        try:
            if hasattr(self, "executor") and self.executor:
                self.executor.shutdown(wait=False)
        except Exception:
            pass


# Convenience alias for backward compatibility
ImageGenerationModelManager = ImageSuperResolutionModelManager
