"""Structured JSON logging configuration.

Configures the Python logging system to output structured JSON logs
using python-json-logger. This enables machine-parseable log output
for production observability while remaining human-readable in dev.

Usage:
    from app.logging_config import setup_logging
    logger = setup_logging()
"""

import logging
import sys
from datetime import datetime, timezone

from pythonjsonlogger.json import JsonFormatter as jsonlogger_base

# Alias for backward compatibility with our CustomJsonFormatter
jsonlogger = type("jsonlogger", (), {"JsonFormatter": jsonlogger_base})

from app.config import settings


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON log formatter with standard fields.

    Adds timestamp, level, logger name, and message to every log entry.
    Extra fields passed via the `extra` dict are merged automatically.
    """

    def add_fields(self, log_record: dict, record: logging.LogRecord, message_dict: dict) -> None:
        """Add standard fields to every log record.

        Args:
            log_record: The output dict that will be serialized to JSON.
            record: The original Python LogRecord.
            message_dict: Dict from the log message if it was a dict.
        """
        super().add_fields(log_record, record, message_dict)

        log_record["timestamp"] = datetime.now(tz=timezone.utc).isoformat()
        log_record["level"] = record.levelname.upper()
        log_record["logger"] = record.name
        log_record["service"] = settings.APP_NAME

        # Remove redundant default fields
        if "levelname" in log_record:
            del log_record["levelname"]
        if "name" in log_record:
            del log_record["name"]


def setup_logging() -> logging.Logger:
    """Configure structured JSON logging for the application.

    Sets up the root logger with a JSON formatter writing to stdout.
    All child loggers inherit this configuration.

    Returns:
        logging.Logger: Configured root application logger.
    """
    # Create formatter
    formatter = CustomJsonFormatter(
        fmt="%(timestamp)s %(level)s %(logger)s %(message)s"
    )

    # Configure stdout handler
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))

    # Suppress noisy third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)

    # Return app-specific logger
    app_logger = logging.getLogger("app")
    app_logger.info("Structured JSON logging initialized", extra={"log_level": settings.LOG_LEVEL})

    return app_logger
