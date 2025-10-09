#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests for Image Format Support

This module tests the handling of various image formats including
format normalization, MIME type generation, and format-specific
processing (e.g., JPEG transparency handling).
"""

import base64
from io import BytesIO

import pytest
from PIL import Image

from image_generator_service.app import get_mime_type, normalize_image_format
from image_generator_service.schemas import ImageFormat
from image_generator_service.upload import normalize_image_format as upload_normalize


class TestFormatNormalization:
    """Test format normalization for PIL compatibility."""

    def test_normalize_jpeg_variants(self):
        """Test normalization of JPEG format variants."""
        assert normalize_image_format("jpg") == "JPEG"
        assert normalize_image_format("JPG") == "JPEG"
        assert normalize_image_format("jpeg") == "JPEG"
        assert normalize_image_format("JPEG") == "JPEG"

    def test_normalize_tiff_variants(self):
        """Test normalization of TIFF format variants."""
        assert normalize_image_format("tif") == "TIFF"
        assert normalize_image_format("TIF") == "TIFF"
        assert normalize_image_format("tiff") == "TIFF"
        assert normalize_image_format("TIFF") == "TIFF"

    def test_normalize_other_formats(self):
        """Test normalization of other formats (no change expected)."""
        assert normalize_image_format("png") == "PNG"
        assert normalize_image_format("PNG") == "PNG"
        assert normalize_image_format("webp") == "WEBP"
        assert normalize_image_format("WEBP") == "WEBP"
        assert normalize_image_format("bmp") == "BMP"
        assert normalize_image_format("BMP") == "BMP"
        assert normalize_image_format("gif") == "GIF"
        assert normalize_image_format("GIF") == "GIF"

    def test_upload_normalize_consistency(self):
        """Test that upload module normalization is consistent."""
        formats_to_test = ["jpg", "jpeg", "tif", "tiff", "png", "webp", "bmp", "gif"]

        for fmt in formats_to_test:
            assert normalize_image_format(fmt) == upload_normalize(
                fmt
            ), f"Inconsistent normalization for format: {fmt}"


class TestMimeTypeGeneration:
    """Test MIME type generation for different formats."""

    def test_mime_type_standard_formats(self):
        """Test MIME type for standard formats."""
        assert get_mime_type("png") == "image/png"
        assert get_mime_type("PNG") == "image/png"
        assert get_mime_type("webp") == "image/webp"
        assert get_mime_type("bmp") == "image/bmp"
        assert get_mime_type("gif") == "image/gif"

    def test_mime_type_jpeg_variants(self):
        """Test MIME type for JPEG variants."""
        # Both jpg and jpeg should map to image/jpeg
        assert get_mime_type("jpg") == "image/jpeg"
        assert get_mime_type("JPG") == "image/jpeg"
        assert get_mime_type("jpeg") == "image/jpeg"
        assert get_mime_type("JPEG") == "image/jpeg"

    def test_mime_type_tiff_variants(self):
        """Test MIME type for TIFF variants."""
        # Both tif and tiff should map to image/tiff
        assert get_mime_type("tif") == "image/tiff"
        assert get_mime_type("TIF") == "image/tiff"
        assert get_mime_type("tiff") == "image/tiff"
        assert get_mime_type("TIFF") == "image/tiff"


class TestImageFormatEnum:
    """Test ImageFormat enum completeness."""

    def test_all_mainstream_formats_available(self):
        """Test that all mainstream formats are in the enum."""
        format_values = {f.value for f in ImageFormat}

        # Check all mainstream formats
        assert "png" in format_values
        assert "jpeg" in format_values
        assert "jpg" in format_values
        assert "webp" in format_values
        assert "bmp" in format_values
        assert "tiff" in format_values
        assert "tif" in format_values
        assert "gif" in format_values

    def test_format_enum_count(self):
        """Test that we have the expected number of formats."""
        assert len(ImageFormat) == 8, "ImageFormat enum should have 8 formats"

    def test_format_enum_access(self):
        """Test that all formats can be accessed."""
        # Should not raise any errors
        _ = ImageFormat.PNG
        _ = ImageFormat.JPEG
        _ = ImageFormat.JPG
        _ = ImageFormat.WEBP
        _ = ImageFormat.BMP
        _ = ImageFormat.TIFF
        _ = ImageFormat.TIF
        _ = ImageFormat.GIF


class TestJPEGTransparencyHandling:
    """Test JPEG format transparency handling."""

    def test_rgba_to_jpeg_conversion(self):
        """Test that RGBA images are converted to RGB for JPEG."""
        # Create an RGBA image (with transparency)
        rgba_image = Image.new("RGBA", (64, 64), (255, 0, 0, 128))

        # Save as JPEG (should handle transparency)
        buffer = BytesIO()
        pil_format = normalize_image_format("jpeg")

        # This should convert RGBA to RGB internally
        if rgba_image.mode in ("RGBA", "LA", "P"):
            rgb_image = rgba_image.convert("RGB")
            rgb_image.save(buffer, format=pil_format, quality=95)
        else:
            rgba_image.save(buffer, format=pil_format)

        # Verify the saved image
        buffer.seek(0)
        saved_image = Image.open(buffer)
        assert saved_image.mode == "RGB", "JPEG should be saved as RGB"

    def test_rgb_to_jpeg_no_conversion(self):
        """Test that RGB images don't need conversion for JPEG."""
        # Create an RGB image
        rgb_image = Image.new("RGB", (64, 64), (255, 0, 0))

        # Save as JPEG
        buffer = BytesIO()
        pil_format = normalize_image_format("jpeg")
        rgb_image.save(buffer, format=pil_format, quality=95)

        # Verify the saved image
        buffer.seek(0)
        saved_image = Image.open(buffer)
        assert saved_image.mode == "RGB"

    def test_png_preserves_transparency(self):
        """Test that PNG format preserves transparency."""
        # Create an RGBA image (with transparency)
        rgba_image = Image.new("RGBA", (64, 64), (255, 0, 0, 128))

        # Save as PNG
        buffer = BytesIO()
        rgba_image.save(buffer, format="PNG")

        # Verify the saved image
        buffer.seek(0)
        saved_image = Image.open(buffer)
        assert saved_image.mode == "RGBA", "PNG should preserve RGBA mode"


class TestFormatSaveCompatibility:
    """Test that all formats can be saved correctly."""

    @pytest.mark.parametrize(
        "format_value,expected_mode",
        [
            ("png", "RGB"),
            ("jpeg", "RGB"),
            ("jpg", "RGB"),
            ("webp", "RGB"),
            ("bmp", "RGB"),
            ("tiff", "RGB"),
            ("tif", "RGB"),
            ("gif", "RGB"),
        ],
    )
    def test_format_save_and_load(self, format_value, expected_mode):
        """Test that each format can be saved and loaded correctly."""
        # Create a test image
        test_image = Image.new("RGB", (64, 64), (100, 150, 200))

        # Normalize format
        pil_format = normalize_image_format(format_value)

        # Save image
        buffer = BytesIO()
        if pil_format == "JPEG":
            test_image.save(buffer, format=pil_format, quality=95)
        else:
            test_image.save(buffer, format=pil_format)

        # Load image
        buffer.seek(0)
        loaded_image = Image.open(buffer)

        # Verify basic properties
        assert loaded_image.size == (64, 64), f"Size mismatch for format {format_value}"
        assert loaded_image.mode in [
            "RGB",
            "RGBA",
            "P",
            "L",
        ], f"Unexpected mode {loaded_image.mode} for format {format_value}"

    def test_all_formats_in_enum_are_saveable(self):
        """Test that all formats in ImageFormat enum can be saved."""
        test_image = Image.new("RGB", (32, 32), (50, 100, 150))

        for image_format in ImageFormat:
            format_value = image_format.value
            pil_format = normalize_image_format(format_value)

            buffer = BytesIO()
            try:
                if pil_format == "JPEG":
                    test_image.save(buffer, format=pil_format, quality=95)
                else:
                    test_image.save(buffer, format=pil_format)

                # Verify we can load it back
                buffer.seek(0)
                loaded = Image.open(buffer)
                assert loaded.size == (32, 32), f"Failed to save/load format: {format_value}"
            except Exception as e:
                pytest.fail(f"Failed to save format {format_value}: {str(e)}")


class TestBase64WithDifferentFormats:
    """Test base64 encoding/decoding with different formats."""

    @pytest.mark.parametrize(
        "format_value", ["png", "jpeg", "jpg", "webp", "bmp", "tiff", "tif", "gif"]
    )
    def test_base64_round_trip(self, format_value):
        """Test base64 encoding and decoding for each format."""
        # Create a test image
        test_image = Image.new("RGB", (32, 32), (255, 128, 0))

        # Normalize format
        pil_format = normalize_image_format(format_value)

        # Convert to base64
        buffer = BytesIO()
        if pil_format == "JPEG":
            test_image.save(buffer, format=pil_format, quality=95)
        else:
            test_image.save(buffer, format=pil_format)

        img_bytes = buffer.getvalue()
        img_b64 = base64.b64encode(img_bytes).decode("utf-8")

        # Get MIME type
        mime_type = get_mime_type(format_value)
        base64_data = f"data:{mime_type};base64,{img_b64}"

        # Verify format
        assert base64_data.startswith(f"data:{mime_type};base64,")

        # Decode back
        _, data = base64_data.split(",", 1)
        decoded_bytes = base64.b64decode(data)
        decoded_image = Image.open(BytesIO(decoded_bytes))

        # Verify size
        assert decoded_image.size == (
            32,
            32,
        ), f"Size mismatch after base64 round trip for {format_value}"

    def test_mime_type_correctness_in_base64(self):
        """Test that MIME types are correct in base64 data URLs."""
        test_image = Image.new("RGB", (16, 16), (255, 0, 0))

        format_mime_map = {
            "png": "image/png",
            "jpeg": "image/jpeg",
            "jpg": "image/jpeg",  # Should map to jpeg
            "webp": "image/webp",
            "bmp": "image/bmp",
            "tiff": "image/tiff",
            "tif": "image/tiff",  # Should map to tiff
            "gif": "image/gif",
        }

        for format_value, expected_mime in format_mime_map.items():
            mime_type = get_mime_type(format_value)
            assert (
                mime_type == expected_mime
            ), f"MIME type mismatch for {format_value}: got {mime_type}, expected {expected_mime}"
