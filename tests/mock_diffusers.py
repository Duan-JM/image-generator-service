#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mock diffusers module for testing purposes.
This allows tests to run without requiring the actual diffusers library installation.
"""


class StableDiffusionPipeline:
    """Mock StableDiffusionPipeline class."""

    @classmethod
    def from_pretrained(cls, model_path, **kwargs):
        return cls()

    def to(self, device):
        return self

    def __call__(self, prompt, **kwargs):
        # Return mock PIL Image
        import numpy as np
        from PIL import Image

        # Create a simple colored image
        img_array = np.random.randint(0, 255, (512, 512, 3), dtype=np.uint8)
        image = Image.fromarray(img_array)

        # Return in the format expected by the pipeline
        class MockResult:
            def __init__(self, images):
                self.images = images

        return MockResult([image])


class DPMSolverMultistepScheduler:
    """Mock DPMSolverMultistepScheduler class."""

    @classmethod
    def from_pretrained(cls, model_path, **kwargs):
        return cls()


class logging:
    """Mock logging module."""

    @staticmethod
    def set_verbosity_error():
        pass

    @staticmethod
    def disable_progress_bar():
        pass
