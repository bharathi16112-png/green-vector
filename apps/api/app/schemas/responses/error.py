"""
Standard error response schema returned by all API endpoints.

Replaces HTML stack traces with structured JSON for frontend consumption.
Registered as the response for all exception handlers in app/main.py.
"""

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """
    Standard error response returned by all API endpoints.

    Fields:
        error:       High-level error category in UPPER_SNAKE_CASE.
                     e.g. "NOT_FOUND", "INVALID_STATE", "INTERNAL_ERROR"
        detail:      Human-readable message for frontend display.
                     500 errors MUST use a generic message (no internal details).
        status_code: HTTP status code (mirrors the HTTP response status).
                     Included for client convenience.
    """

    error: str
    detail: str
    status_code: int
