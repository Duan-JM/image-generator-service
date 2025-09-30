#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Logging Configuration for Image Generator Service

This module provides logging setup and utilities for the image generator service,
including structured logging, request tracing, and performance monitoring.

Author: Duan-JM
"""

import json
import logging
import logging.handlers
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Union


class JSONFormatter(logging.Formatter):
    """
    Custom JSON formatter for structured logging.
    """

    def format(self, record: logging.LogRecord) -> str:
        """
        Format log record as JSON.

        Args:
            record (logging.LogRecord): Log record to format

        Returns:
            str: JSON formatted log message
        """
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in [
                "name",
                "msg",
                "args",
                "levelname",
                "levelno",
                "pathname",
                "filename",
                "module",
                "exc_info",
                "exc_text",
                "stack_info",
                "lineno",
                "funcName",
                "created",
                "msecs",
                "relativeCreated",
                "thread",
                "threadName",
                "processName",
                "process",
                "getMessage",
            ]:
                try:
                    json.dumps(value)  # Test if value is JSON serializable
                    log_data[key] = value
                except (TypeError, ValueError):
                    log_data[key] = str(value)

        return json.dumps(log_data)


class RequestLogger:
    """
    Logger for tracking API requests and performance.
    """

    def __init__(self, logger: logging.Logger):
        """
        Initialize request logger.

        Args:
            logger (logging.Logger): Base logger instance
        """
        self.logger = logger

    def log_request_start(self, request_id: str, method: str, path: str, **kwargs):
        """
        Log the start of a request.

        Args:
            request_id (str): Unique request identifier
            method (str): HTTP method
            path (str): Request path
            **kwargs: Additional context
        """
        self.logger.info(
            "Request started",
            extra={
                "request_id": request_id,
                "method": method,
                "path": path,
                "event": "request_start",
                **kwargs,
            },
        )

    def log_request_end(self, request_id: str, status_code: int, duration_ms: float, **kwargs):
        """
        Log the end of a request.

        Args:
            request_id (str): Unique request identifier
            status_code (int): HTTP status code
            duration_ms (float): Request duration in milliseconds
            **kwargs: Additional context
        """
        level = logging.INFO if status_code < 400 else logging.WARNING
        self.logger.log(
            level,
            "Request completed",
            extra={
                "request_id": request_id,
                "status_code": status_code,
                "duration_ms": duration_ms,
                "event": "request_end",
                **kwargs,
            },
        )

    def log_generation_start(self, request_id: str, prompt: str, **kwargs):
        """
        Log the start of image generation.

        Args:
            request_id (str): Unique request identifier
            prompt (str): Generation prompt
            **kwargs: Additional context
        """
        self.logger.info(
            "Image generation started",
            extra={
                "request_id": request_id,
                "prompt": prompt[:100] + "..." if len(prompt) > 100 else prompt,
                "event": "generation_start",
                **kwargs,
            },
        )

    def log_generation_end(
        self, request_id: str, success: bool, duration_ms: float, num_images: int = 0, **kwargs
    ):
        """
        Log the end of image generation.

        Args:
            request_id (str): Unique request identifier
            success (bool): Whether generation was successful
            duration_ms (float): Generation duration in milliseconds
            num_images (int): Number of images generated
            **kwargs: Additional context
        """
        level = logging.INFO if success else logging.ERROR
        self.logger.log(
            level,
            "Image generation completed",
            extra={
                "request_id": request_id,
                "success": success,
                "duration_ms": duration_ms,
                "num_images": num_images,
                "event": "generation_end",
                **kwargs,
            },
        )

    def log_upload_start(self, request_id: str, provider: str, **kwargs):
        """
        Log the start of image upload.

        Args:
            request_id (str): Unique request identifier
            provider (str): Upload provider
            **kwargs: Additional context
        """
        self.logger.info(
            "Image upload started",
            extra={
                "request_id": request_id,
                "provider": provider,
                "event": "upload_start",
                **kwargs,
            },
        )

    def log_upload_end(
        self,
        request_id: str,
        success: bool,
        duration_ms: float,
        url: Optional[str] = None,
        **kwargs,
    ):
        """
        Log the end of image upload.

        Args:
            request_id (str): Unique request identifier
            success (bool): Whether upload was successful
            duration_ms (float): Upload duration in milliseconds
            url (Optional[str]): Uploaded image URL
            **kwargs: Additional context
        """
        level = logging.INFO if success else logging.ERROR
        self.logger.log(
            level,
            "Image upload completed",
            extra={
                "request_id": request_id,
                "success": success,
                "duration_ms": duration_ms,
                "url": url,
                "event": "upload_end",
                **kwargs,
            },
        )


def setup_logger(
    name: str,
    level: str = "INFO",
    log_file: Optional[str] = None,
    json_format: bool = False,
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5,
) -> logging.Logger:
    """
    Set up a logger with appropriate handlers and formatting.

    Args:
        name (str): Logger name
        level (str): Logging level
        log_file (Optional[str]): Log file path
        json_format (bool): Whether to use JSON formatting
        max_bytes (int): Maximum log file size before rotation
        backup_count (int): Number of backup files to keep

    Returns:
        logging.Logger: Configured logger
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))

    # Remove existing handlers to avoid duplicates
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # Choose formatter
    if json_format:
        formatter = JSONFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s:%(lineno)d: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, level.upper()))
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler (if specified)
    if log_file:
        # Create log directory if it doesn't exist
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.handlers.RotatingFileHandler(
            log_file, maxBytes=max_bytes, backupCount=backup_count
        )
        file_handler.setLevel(getattr(logging, level.upper()))
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def setup_service_logging(config) -> Dict[str, logging.Logger]:
    """
    Set up logging for the entire service.

    Args:
        config: Service configuration object

    Returns:
        Dict[str, logging.Logger]: Dictionary of configured loggers
    """
    # Create logs directory
    Path("./logs").mkdir(exist_ok=True)

    loggers = {}

    # Main service logger
    loggers["main"] = setup_logger(
        "image_generator_service",
        level=config.LOG_LEVEL,
        log_file="./logs/service.log",
        json_format=False,
    )

    # Request logger (for API requests)
    loggers["requests"] = setup_logger(
        "image_generator_service.requests",
        level=config.LOG_LEVEL,
        log_file="./logs/requests.log",
        json_format=True,
    )

    # Model logger (for model operations)
    loggers["model"] = setup_logger(
        "image_generator_service.model",
        level=config.LOG_LEVEL,
        log_file="./logs/model.log",
        json_format=False,
    )

    # Upload logger (for image hosting)
    loggers["upload"] = setup_logger(
        "image_generator_service.upload",
        level=config.LOG_LEVEL,
        log_file="./logs/upload.log",
        json_format=True,
    )

    return loggers


class PerformanceTimer:
    """
    Context manager for timing operations.
    """

    def __init__(self, logger: logging.Logger, operation: str, request_id: Optional[str] = None):
        """
        Initialize performance timer.

        Args:
            logger (logging.Logger): Logger to use
            operation (str): Name of the operation being timed
            request_id (Optional[str]): Request identifier
        """
        self.logger = logger
        self.operation = operation
        self.request_id = request_id
        self.start_time = None
        self.end_time = None

    def __enter__(self):
        """
        Start timing.

        Returns:
            PerformanceTimer: Self
        """
        self.start_time = time.time()
        extra = {"operation": self.operation, "event": "operation_start"}
        if self.request_id:
            extra["request_id"] = self.request_id

        self.logger.debug(f"Started {self.operation}", extra=extra)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """
        End timing and log results.

        Args:
            exc_type: Exception type (if any)
            exc_val: Exception value (if any)
            exc_tb: Exception traceback (if any)
        """
        self.end_time = time.time()
        duration_ms = (self.end_time - self.start_time) * 1000

        extra = {
            "operation": self.operation,
            "duration_ms": duration_ms,
            "event": "operation_end",
            "success": exc_type is None,
        }
        if self.request_id:
            extra["request_id"] = self.request_id

        level = logging.INFO if exc_type is None else logging.ERROR
        self.logger.log(level, f"Completed {self.operation} in {duration_ms:.2f}ms", extra=extra)

    def get_duration_ms(self) -> Optional[float]:
        """
        Get operation duration in milliseconds.

        Returns:
            Optional[float]: Duration in milliseconds, None if not completed
        """
        if self.start_time is None:
            return None

        end_time = self.end_time or time.time()
        return (end_time - self.start_time) * 1000
