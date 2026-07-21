
from __future__ import annotations

from typing import Any


class AppError(Exception):

    def __init__(
        self,
        message: str,
        *,
        code: str = "APP_ERROR",
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}

class NotFoundError(AppError):
    def __init__(self, message: str = "Resource not found", **kwargs: Any) -> None:
        super().__init__(message, code="NOT_FOUND", status_code=404, **kwargs)

class UnauthorizedError(AppError):
    def __init__(self, message: str = "Unauthorized", **kwargs: Any) -> None:
        super().__init__(message, code="UNAUTHORIZED", status_code=401, **kwargs)

class ForbiddenError(AppError):
    def __init__(self, message: str = "Forbidden", **kwargs: Any) -> None:
        super().__init__(message, code="FORBIDDEN", status_code=403, **kwargs)

class ConflictError(AppError):
    def __init__(self, message: str = "Conflict", **kwargs: Any) -> None:
        super().__init__(message, code="CONFLICT", status_code=409, **kwargs)

class ValidationAppError(AppError):
    def __init__(self, message: str = "Validation error", **kwargs: Any) -> None:
        super().__init__(message, code="VALIDATION_ERROR", status_code=422, **kwargs)

class ConnectionError_(AppError):
    def __init__(self, message: str = "Connection failed", **kwargs: Any) -> None:
        super().__init__(message, code="CONNECTION_ERROR", status_code=502, **kwargs)

class AuthenticationFailureError(AppError):
    def __init__(self, message: str = "Authentication failed", **kwargs: Any) -> None:
        super().__init__(message, code="AUTH_FAILURE", status_code=401, **kwargs)

class UnsupportedDatabaseError(AppError):
    def __init__(self, message: str = "Unsupported database type", **kwargs: Any) -> None:
        super().__init__(message, code="UNSUPPORTED_DB", status_code=400, **kwargs)

class QualityRuleError(AppError):
    def __init__(self, message: str = "Quality rule error", **kwargs: Any) -> None:
        super().__init__(message, code="QUALITY_ERROR", status_code=400, **kwargs)
