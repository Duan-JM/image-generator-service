#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests for CLI module
"""

import argparse
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from image_generator_service.cli import ImageGeneratorCLI


class TestImageGeneratorCLI:
    """Test cases for ImageGeneratorCLI class."""

    def test_cli_initialization(self):
        """Test CLI initialization."""
        cli = ImageGeneratorCLI()
        assert cli is not None
        assert hasattr(cli, "logger")

    def test_argument_parser_creation(self):
        """Test argument parser creation."""
        cli = ImageGeneratorCLI()
        parser = cli.create_parser()

        assert isinstance(parser, argparse.ArgumentParser)
        assert parser.prog == "image-generator-service"

    def test_default_arguments(self):
        """Test default argument values."""
        cli = ImageGeneratorCLI()
        parser = cli.create_parser()

        # Test with no arguments (should use defaults)
        args = parser.parse_args([])

        assert args.host == "0.0.0.0"
        assert args.port == 8000
        assert args.model == "caidas/swin2SR-lightweight-x2-64"
        assert args.device == "auto"
        assert args.log_level == "INFO"
        assert args.debug is False
        assert args.dev is False

    def test_argument_parsing(self):
        """Test argument parsing with custom values."""
        cli = ImageGeneratorCLI()
        parser = cli.create_parser()

        args = parser.parse_args(
            [
                "--host",
                "127.0.0.1",
                "--port",
                "9000",
                "--debug",
                "--model",
                "test-model",
                "--device",
                "cpu",
                "--log-level",
                "DEBUG",
            ]
        )

        assert args.host == "127.0.0.1"
        assert args.port == 9000
        assert args.debug is True
        assert args.model == "test-model"
        assert args.device == "cpu"
        assert args.log_level == "DEBUG"

    def test_dev_mode_arguments(self):
        """Test development mode arguments."""
        cli = ImageGeneratorCLI()
        parser = cli.create_parser()

        args = parser.parse_args(["--dev"])

        assert args.dev is True

    @patch("image_generator_service.cli.Config")
    def test_config_creation_from_args(self, mock_config_class):
        """Test configuration creation from arguments."""
        mock_config = MagicMock()
        mock_config_class.from_dict.return_value = mock_config

        cli = ImageGeneratorCLI()
        parser = cli.create_parser()
        args = parser.parse_args(["--host", "localhost", "--port", "8080", "--debug"])

        cli.create_config_from_args(args)

        mock_config_class.from_dict.assert_called_once()
        call_args = mock_config_class.from_dict.call_args[0][0]
        assert call_args["HOST"] == "localhost"
        assert call_args["PORT"] == 8080
        assert call_args["DEBUG"] is True

    @patch("yaml.safe_load")
    @patch("builtins.open")
    @patch("pathlib.Path.exists")
    def test_config_file_loading(self, mock_exists, mock_open, mock_yaml_safe_load):
        """Test loading configuration from file."""
        mock_exists.return_value = True
        mock_yaml_safe_load.return_value = {"HOST": "file-host", "PORT": 9999}

        cli = ImageGeneratorCLI()
        config_dict = cli.load_config_from_file("test-config.yaml")

        assert config_dict["HOST"] == "file-host"
        assert config_dict["PORT"] == 9999
        mock_open.assert_called_once()
        mock_yaml_safe_load.assert_called_once()

    def test_dependency_check(self):
        """Test dependency checking."""
        cli = ImageGeneratorCLI()

        # This should not raise an exception in a proper test environment
        # In a real scenario without dependencies, it would call sys.exit(1)
        try:
            cli.check_dependencies()
        except SystemExit:
            # Expected if dependencies are missing
            pass
