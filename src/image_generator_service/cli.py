#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CLI Module for Image Generator Service

This module provides command line interface for the Image Generator Service,
replacing the old main.py approach with a cleaner, more maintainable CLI structure.

Author: Your Name
Date: 2025年9月29日
Version: 1.0.0
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional

# Add src to Python path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from image_generator_service import Config, get_service


class ImageGeneratorCLI:
    """Command line interface for Image Generator Service."""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def create_parser(self) -> argparse.ArgumentParser:
        """Create and configure argument parser."""
        parser = argparse.ArgumentParser(
            prog="image-generator-service",
            description="Image Enhancement Service - AI-powered image super-resolution",
            formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        )

        # Server configuration
        server_group = parser.add_argument_group("Server Configuration")
        server_group.add_argument(
            "--host",
            type=str,
            default="0.0.0.0",
            help="Host to bind the server to",
        )
        server_group.add_argument(
            "--port",
            type=int,
            default=8000,
            help="Port to bind the server to",
        )
        server_group.add_argument(
            "--workers",
            type=int,
            help="Number of worker processes (auto-detected if not specified)",
        )
        server_group.add_argument(
            "--debug",
            action="store_true",
            help="Enable debug mode",
        )

        # Model configuration
        model_group = parser.add_argument_group("Model Configuration")
        model_group.add_argument(
            "--model",
            type=str,
            default="caidas/swin2SR-lightweight-x2-64",
            help="Super-resolution model name or path",
        )
        model_group.add_argument(
            "--device",
            type=str,
            choices=["auto", "cpu", "cuda", "mps"],
            default="auto",
            help="Device to use for inference",
        )
        model_group.add_argument(
            "--model-cache-dir",
            type=str,
            default="./models",
            help="Directory to cache models",
        )

        # Image configuration
        image_group = parser.add_argument_group("Image Configuration")
        image_group.add_argument(
            "--disable-auto-upload",
            action="store_true",
            help="Disable automatic image uploading",
        )
        image_group.add_argument(
            "--image-host-provider",
            type=str,
            choices=["imgur", "sm.ms", "aws_s3", "local"],
            default="local",
            help="Default image hosting provider",
        )
        image_group.add_argument(
            "--local-save-path",
            type=str,
            default="./generated_images",
            help="Local directory to save images",
        )

        # Configuration file
        config_group = parser.add_argument_group("Configuration")
        config_group.add_argument(
            "--config",
            type=str,
            help="Path to configuration file (YAML)",
        )
        config_group.add_argument(
            "--log-level",
            type=str,
            choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
            default="INFO",
            help="Logging level",
        )

        # Development options
        dev_group = parser.add_argument_group("Development")
        dev_group.add_argument(
            "--dev",
            action="store_true",
            help="Enable development mode (debug + single worker + verbose logging)",
        )
        dev_group.add_argument(
            "--single-process",
            action="store_true",
            help="Run in single process mode (recommended for development and debugging)",
        )

        return parser

    def load_config_from_file(self, config_path: str) -> dict:
        """Load configuration from YAML file."""
        try:
            import yaml
        except ImportError:
            self.logger.error("PyYAML is required for config file support")
            sys.exit(1)

        config_file = Path(config_path)
        if not config_file.exists():
            self.logger.error(f"Configuration file not found: {config_path}")
            sys.exit(1)

        try:
            with open(config_file, "r") as f:
                return yaml.safe_load(f)
        except yaml.YAMLError as e:
            self.logger.error(f"Error parsing config file: {e}")
            sys.exit(1)

    def create_config_from_args(self, args: argparse.Namespace) -> Config:
        """Create configuration object from command line arguments."""
        config_dict = {}

        # Load from config file if specified
        if args.config:
            config_dict.update(self.load_config_from_file(args.config))

        # Override with command line arguments
        config_dict.update(
            {
                "HOST": args.host,
                "PORT": args.port,
                "DEBUG": args.debug,
                "MODEL_NAME": args.model,
                "DEVICE": args.device,
                "MODEL_CACHE_DIR": args.model_cache_dir,
                "AUTO_UPLOAD": not args.disable_auto_upload,
                "IMAGE_HOST_PROVIDER": args.image_host_provider,
                "LOCAL_SAVE_PATH": args.local_save_path,
                "LOG_LEVEL": args.log_level,
            }
        )

        if args.workers is not None:
            config_dict["WORKERS"] = args.workers

        # Development mode overrides
        if args.dev:
            config_dict.update(
                {
                    "DEBUG": True,
                    "WORKERS": 1,
                    "LOG_LEVEL": "DEBUG",
                }
            )

        return Config.from_dict(config_dict)

    def print_startup_banner(self, config: Config):
        """Print startup banner with service information."""
        print("=" * 60)
        print("🎨 Image Generator Service")
        print("=" * 60)
        print(f"Version: {config.SERVICE_VERSION}")
        print(f"Host: {config.HOST}")
        print(f"Port: {config.PORT}")
        print(f"Workers: {config.WORKERS}")
        print(f"Debug: {config.DEBUG}")
        print(f"Model: {config.MODEL_NAME}")
        print(f"Device: {config.DEVICE}")
        print(f"Log Level: {config.LOG_LEVEL}")
        print("=" * 60)

    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown."""
        import signal

        def signal_handler(signum, frame):
            print(f"\n⚠️  Received signal {signum}. Shutting down gracefully...")
            sys.exit(0)

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

    def check_dependencies(self):
        """Check if all required dependencies are available."""
        missing_deps = []
        dependencies = [
            ("torch", "torch"),
            ("transformers", "transformers"),
            ("PIL", "Pillow"),
            ("sanic", "sanic"),
            ("httpx", "httpx"),
        ]

        for import_name, package_name in dependencies:
            try:
                __import__(import_name)
            except ImportError:
                missing_deps.append(package_name)

        if missing_deps:
            print("❌ Error: Missing required dependencies:")
            for dep in missing_deps:
                print(f"  - {dep}")
            print("\n💡 Install missing dependencies with:")
            print("  poetry install")
            sys.exit(1)

    def run(self, args: Optional[list] = None) -> None:
        """Main CLI entry point."""
        parser = self.create_parser()
        parsed_args = parser.parse_args(args)

        # Setup basic logging
        logging.basicConfig(
            level=getattr(logging, parsed_args.log_level),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )

        try:
            # Check dependencies
            self.check_dependencies()

            # Setup signal handlers
            self.setup_signal_handlers()

            # Create configuration
            config = self.create_config_from_args(parsed_args)

            # Print startup banner
            self.print_startup_banner(config)

            # Create and run service
            ImageGeneratorService = get_service()
            service = ImageGeneratorService(config)

            # Run the service with single process if requested
            if parsed_args.single_process or parsed_args.dev:
                service.run(
                    host=config.HOST,
                    port=config.PORT,
                    workers=1,
                    debug=config.DEBUG,
                    single_process=True,
                )
            else:
                service.run(
                    host=config.HOST,
                    port=config.PORT,
                    workers=config.WORKERS,
                    debug=config.DEBUG,
                )

        except KeyboardInterrupt:
            print("\n👋 Shutdown requested by user")
            sys.exit(0)
        except Exception as e:
            self.logger.error(f"Error starting service: {e}")
            if parsed_args.debug or parsed_args.dev:
                import traceback

                traceback.print_exc()
            sys.exit(1)


def main():
    """Main entry point for CLI."""
    cli = ImageGeneratorCLI()
    cli.run()


if __name__ == "__main__":
    main()
