#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Image Super-Resolution Model Manager

This module provides a comprehensive image super-resolution model management system
using SwinIR and other transformer-based models. It handles model loading, image processing,
and resource management with proper error handling and logging capabilities.

Author: Duan-JM
"""
import gc
import os
import time
import uuid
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

        # Setup logging - 使用简化的logger名称，避免重复输出
        self.logger = setup_logger(
            "image_enhancement", level=os.getenv("IMG_ENHANCE_LOG_LEVEL", "INFO")
        )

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

    def load_model(self) -> None:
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
                # Check available gpu memory before loading
                self._check_available_memory()
                self.processor, self.model = self._load_model()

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

    def _load_model(self) -> Tuple[AutoImageProcessor, AutoModelForImageToImage]:
        """
        load the super-resolution model and processor.

        Returns:
            Tuple[AutoImageProcessor, AutoModelForImageToImage]: Loaded processor and model

        Raises:
            Exception: If loading fails
        """
        # Check if offline mode is enabled via environment variables
        offline_mode = (
            os.getenv("HF_HUB_OFFLINE", "0") == "1" or os.getenv("TRANSFORMERS_OFFLINE", "0") == "1"
        )

        # Load processor
        processor = AutoImageProcessor.from_pretrained(
            self.model_name,
            cache_dir=self.cache_dir,
            use_fast=True,
            local_files_only=offline_mode,  # Force offline if env var set
        )

        # Load model
        model = AutoModelForImageToImage.from_pretrained(
            self.model_name,
            cache_dir=self.cache_dir,
            local_files_only=offline_mode,  # Force offline if env var set
        )
        model = model.to(self.device)
        model.eval()

        return processor, model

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

    def enhance_images(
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
                # 简化验证：只检查基本条件
                if not images:
                    raise ImageGenerationError("No images provided for enhancement")

                # batch process images
                enhanced_images = self._enhance_images(images, options)

                # Post-processing
                self.generation_count += len(enhanced_images)

                self.logger.info(
                    f"Enhanced {len(enhanced_images)} images",
                    extra={
                        "request_id": request_id,
                        "num_images": len(enhanced_images),
                    },
                )

                return enhanced_images

            except Exception as e:
                self.logger.error(
                    f"Image enhancement failed: {str(e)}",
                    extra={"request_id": request_id, "num_images": len(images)},
                )
                raise ImageGenerationError(f"Enhancement failed: {str(e)}")
            finally:
                # Clean up GPU memory
                if self.device.startswith("cuda"):
                    try:
                        torch.cuda.empty_cache()
                    except Exception:
                        pass

    def _enhance_images(
        self,
        images: List[Image.Image],
        options: GenerationOptions,
    ) -> List[Image.Image]:
        """
        Enhance images using super-resolution.

        Args:
            images (List[Image.Image]): Input images
            options (GenerationOptions): Processing parameters

        Returns:
            List[Image.Image]: Enhanced images
        """
        # 一次性转换所有图片为RGB
        rgb_images = [img.convert("RGB") for img in images]
        enhanced_images = []

        # 使用 inference_mode (比 no_grad 更快)
        with torch.inference_mode():
            # 批量处理图片
            for i in range(0, len(rgb_images), self.batch_size):
                batch = rgb_images[i : i + self.batch_size]

                inputs = self.processor(images=batch, return_tensors="pt").pixel_values.to(
                    self.device
                )
                outputs = self.model(pixel_values=inputs)

                # 提取重建结果
                recon = getattr(outputs, "reconstruction", outputs)
                recon = recon.detach().cpu().clamp_(0, 1).numpy()
                # recon.shape = (B, C, H, W)

                # 转换为 PIL 图片
                for j in range(recon.shape[0]):
                    img_array = np.moveaxis(recon[j], 0, -1)
                    enhanced_img = Image.fromarray((img_array * 255.0).round().astype(np.uint8))
                    enhanced_images.append(enhanced_img)

        return enhanced_images

    def _validate_enhancement_request(
        self, images: List[Image.Image], options: GenerationOptions
    ) -> None:
        """
        Validate image enhancement request parameters.
        简化版本：只做必要的基本检查，避免性能开销。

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

        # 只检查极端情况，避免逐个检查的开销
        # 对于单图场景，跳过复杂的内存计算

    def unload_model(self) -> None:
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

    def reload_model(self) -> None:
        """
        Reload the model (useful for switching configurations).
        """
        self.unload_model()
        self.load_model()

    def switch_model(self, new_model_name: str) -> None:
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
            self.unload_model()
            self.load_model()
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

    def cleanup(self) -> None:
        """
        Clean up resources.
        """
        self.unload_model()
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
