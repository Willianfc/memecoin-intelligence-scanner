"""Logging estruturado com structlog.

Formato JSON em produção, console colorido em desenvolvimento.
Sanitiza campos sensíveis antes de logar.
"""

import logging
import re
import sys

import structlog

from app.core.config import settings

_SENSITIVE_KEYS = re.compile(
    r"(api[_-]?key|token|secret|password|seed|private[_-]?key)", re.IGNORECASE
)


def _sanitize(logger, method, event_dict):
    """Remove/redige valores de chaves sensíveis em todos os logs."""
    for key in list(event_dict.keys()):
        if _SENSITIVE_KEYS.search(key) and key not in ("event",):
            event_dict[key] = "***REDACTED***"
    return event_dict


def setup_logging() -> None:
    level = logging.DEBUG if settings.debug else logging.INFO

    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=level,
    )

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        _sanitize,
    ]

    if settings.debug:
        renderer = structlog.dev.ConsoleRenderer(colors=True)
    else:
        renderer = structlog.processors.JSONRenderer()

    structlog.configure(
        processors=shared_processors + [renderer],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        logger_factory=structlog.PrintLoggerFactory(sys.stdout),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
