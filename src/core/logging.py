"""
ArchonFlow — Observability & Logging Setup.

Configures structured logging with Rich for local development
and OpenTelemetry/Logfire for production tracing.
"""

from __future__ import annotations

import logging
import sys
from typing import TYPE_CHECKING

from rich.console import Console
from rich.logging import RichHandler

if TYPE_CHECKING:
    from src.core.config import Settings

# Shared console for rich output
console = Console()


def setup_logging(settings: Settings) -> logging.Logger:
    """
    Configure the application-wide logger.

    - Development: Rich console handler with pretty formatting
    - Production: JSON-structured logging + OpenTelemetry export

    Args:
        settings: Application settings (determines log level and environment).

    Returns:
        The configured root logger for the application.
    """
    logger = logging.getLogger("archonflow")
    logger.setLevel(settings.log_level)

    # Clear any existing handlers
    logger.handlers.clear()

    if settings.is_development:
        # Rich handler for beautiful terminal output
        rich_handler = RichHandler(
            console=console,
            show_time=True,
            show_path=True,
            markup=True,
            rich_tracebacks=True,
            tracebacks_show_locals=True,
        )
        rich_handler.setFormatter(
            logging.Formatter("%(message)s", datefmt="[%X]")
        )
        logger.addHandler(rich_handler)
    else:
        # Production: structured JSON logging
        json_handler = logging.StreamHandler(sys.stdout)
        json_handler.setFormatter(
            logging.Formatter(
                '{"timestamp":"%(asctime)s","level":"%(levelname)s",'
                '"logger":"%(name)s","message":"%(message)s"}',
                datefmt="%Y-%m-%dT%H:%M:%S%z",
            )
        )
        logger.addHandler(json_handler)

    # Optionally configure Logfire for OpenTelemetry tracing
    if settings.logfire_token:
        _setup_logfire(settings)

    logger.info(
        "Logging initialized — env=%s level=%s",
        settings.app_env.value,
        settings.log_level,
    )
    return logger


def _setup_logfire(settings: Settings) -> None:
    """
    Configure Pydantic Logfire for distributed tracing.

    Logfire provides OpenTelemetry-based observability natively
    integrated with Pydantic AI agents.
    """
    try:
        import logfire

        logfire.configure(
            token=settings.logfire_token.get_secret_value() if settings.logfire_token else None,
            service_name=settings.app_name,
            environment=settings.app_env.value,
        )
        logging.getLogger("archonflow").info("Logfire tracing enabled")
    except ImportError:
        logging.getLogger("archonflow").warning(
            "Logfire not installed — skipping OpenTelemetry setup"
        )


def get_logger(name: str = "archonflow") -> logging.Logger:
    """
    Get a named child logger.

    Args:
        name: Logger name, typically the module name.

    Returns:
        A child logger under the 'archonflow' namespace.
    """
    return logging.getLogger(f"archonflow.{name}")
