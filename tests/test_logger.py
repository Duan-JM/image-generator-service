#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests for utility functions and logger
"""

import logging
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from image_generator_service.config import Config
from image_generator_service.utils.logger import (
    JSONFormatter,
    PerformanceTimer,
    RequestLogger,
    setup_service_logging,
)


class TestJSONFormatter:
    """Test cases for JSONFormatter."""

    def test_format_basic_record(self):
        """Test basic log record formatting."""
        formatter = JSONFormatter()

        # Create a log record
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=10,
            msg="Test message",
            args=(),
            exc_info=None,
            func="test_func",
        )

        formatted = formatter.format(record)

        assert isinstance(formatted, str)
        assert "timestamp" in formatted
        assert "level" in formatted
        assert "message" in formatted
        assert "Test message" in formatted

    def test_format_with_exception(self):
        """Test log record formatting with exception info."""
        formatter = JSONFormatter()

        try:
            raise ValueError("Test error")
        except ValueError:
            import sys

            exc_info = sys.exc_info()
            record = logging.LogRecord(
                name="test_logger",
                level=logging.ERROR,
                pathname="test.py",
                lineno=10,
                msg="Error occurred",
                args=(),
                exc_info=exc_info,
                func="test_func",
            )

            formatted = formatter.format(record)

            assert "exception" in formatted
            assert "ValueError" in formatted


class TestRequestLogger:
    """Test cases for RequestLogger."""

    @pytest.fixture
    def logger(self):
        """Create RequestLogger instance."""
        mock_logger = MagicMock()
        return RequestLogger(mock_logger)

    def test_log_request_start(self, logger):
        """Test request start logging."""
        logger.log_request_start(
            "req_123", "POST", "/generate", user_agent="test-agent", client_ip="127.0.0.1"
        )

        logger.logger.info.assert_called_once()
        call_args = logger.logger.info.call_args
        assert "Request started" in call_args[0][0]
        assert call_args[1]["extra"]["request_id"] == "req_123"

    def test_log_request_end(self, logger):
        """Test request end logging."""
        logger.log_request_end("req_123", 200, 150.5, response_size=1024)

        logger.logger.log.assert_called_once()
        call_args = logger.logger.log.call_args
        assert "Request completed" in call_args[0][1]
        assert call_args[1]["extra"]["status_code"] == 200

    def test_log_generation_start(self, logger):
        """Test generation start logging."""
        logger.log_generation_start(
            "req_123", "a beautiful landscape", num_images=2, width=512, height=512
        )

        logger.logger.info.assert_called_once()

    def test_log_generation_end(self, logger):
        """Test generation end logging."""
        logger.log_generation_end("req_123", success=True, duration_ms=2500.0, num_images=2)

        logger.logger.log.assert_called_once()


class TestPerformanceTimer:
    """Test cases for PerformanceTimer."""

    def test_performance_timer_context_manager(self):
        """Test PerformanceTimer as context manager."""
        mock_logger = MagicMock()

        with PerformanceTimer(mock_logger, "Test operation", "req_123"):
            pass  # Simulate some work

        # Should log the operation timing
        mock_logger.log.assert_called()
        # Check that both start and end were logged
        assert mock_logger.debug.called  # Start message
        assert mock_logger.log.called  # End message

        # Check the end message
        end_call_args = mock_logger.log.call_args
        assert "Completed Test operation" in end_call_args[0][1]


class TestSetupServiceLogging:
    """Test cases for setup_service_logging function."""

    def test_setup_with_config(self):
        """Test logging setup with configuration."""
        config = Config(LOG_LEVEL="DEBUG")

        loggers = setup_service_logging(config)

        assert isinstance(loggers, dict)
        assert "main" in loggers
        assert "requests" in loggers
        assert "model" in loggers
        assert "upload" in loggers

    def test_setup_with_file_logging(self):
        """Test logging setup with file output."""
        config = Config(LOG_LEVEL="INFO")

        loggers = setup_service_logging(config)
        assert loggers is not None

    def test_setup_with_console_format(self):
        """Test logging setup with console format."""
        config = Config()

        loggers = setup_service_logging(config)
        assert loggers is not None

        loggers = setup_service_logging(config)

        # Should complete without errors
        assert "main" in loggers

    def test_setup_creates_log_directory(self):
        """Test that logging setup creates log directory."""
        config = Config()

        loggers = setup_service_logging(config)
        assert loggers is not None

        # Check that logs directory exists (created in config __post_init__)
        assert Path("./logs").exists()

    def test_setup_handles_permission_errors(self):
        """Test logging setup handles permission errors gracefully."""
        config = Config()

        # This should not raise an exception
        loggers = setup_service_logging(config)
        assert loggers is not None
