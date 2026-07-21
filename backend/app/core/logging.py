
from __future__ import annotations

import logging
import re
import sys
from typing import Any

import structlog

_SECRET_PATTERNS = [
    re.compile(r"(password['\"]?\s*[:=]\s*['\"]?)([^'\"\s,}]+)", re.I),
    re.compile(r"(encrypted_password['\"]?\s*[:=]\s*['\"]?)([^'\"\s,}]+)", re.I),
    re.compile(r"(secret_key['\"]?\s*[:=]\s*['\"]?)([^'\"\s,}]+)", re.I),
    re.compile(r"(authorization:\s*bearer\s+)(\S+)", re.I),
    re.compile(r"(postgresql(?:\+psycopg)?://[^:]+:)([^@]+)(@)", re.I),
    re.compile(r"(mysql://[^:]+:)([^@]+)(@)", re.I),
]

def redact_secrets(value: str) -> str:
    redacted = value
    for pattern in _SECRET_PATTERNS:
        redacted = pattern.sub(
            r"\1***REDACTED***\3" if pattern.groups >= 3 else r"\1***REDACTED***", redacted
        )
    return redacted

def _redact_processor(_logger: Any, _method: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    for key, val in list(event_dict.items()):
        if isinstance(val, str):
            event_dict[key] = redact_secrets(val)
        elif key.lower() in {"password", "encrypted_password", "token", "secret"}:
            event_dict[key] = "***REDACTED***"
    return event_dict

def setup_logging(json_logs: bool = True) -> None:
    if json_logs:
        renderer: Any = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer()

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            _redact_processor,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
    )
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)

def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
