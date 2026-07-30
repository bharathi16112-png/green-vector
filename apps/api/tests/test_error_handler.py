"""
Unit tests for ErrorResponse model and exception handlers (Module 06.5, Task 1.1)

Tests:
- ErrorResponse serialization
- Global exception handler (500 INTERNAL_ERROR)
- HTTP exception handler (404, 409, 503, etc.)
- Structured logging with required fields
- 500 errors sanitize internal exception details
"""

import pytest
from unittest.mock import patch, MagicMock
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

from app.schemas.responses.error import ErrorResponse
from app.main import http_exception_handler, global_exception_handler


# ---------------------------------------------------------------------------
# Test ErrorResponse Model
# ---------------------------------------------------------------------------

def test_error_response_serializes():
    """Test ErrorResponse model serializes correctly."""
    response = ErrorResponse(
        error="NOT_FOUND",
        detail="Mission m-123 not found",
        status_code=404
    )
    dumped = response.model_dump()
    assert dumped["error"] == "NOT_FOUND"
    assert dumped["detail"] == "Mission m-123 not found"
    assert dumped["status_code"] == 404


def test_error_response_round_trip():
    """Test ErrorResponse deserializes from dict."""
    data = {
        "error": "INVALID_STATE",
        "detail": "Cannot approve mission in DRAFT state",
        "status_code": 409
    }
    response = ErrorResponse.model_validate(data)
    assert response.error == "INVALID_STATE"
    assert response.detail == "Cannot approve mission in DRAFT state"
    assert response.status_code == 409


# ---------------------------------------------------------------------------
# Test HTTP Exception Handler
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_http_exception_handler_404():
    """Test HTTPException handler returns ErrorResponse for 404."""
    request = MagicMock(spec=Request)
    request.url.path = "/api/v1/missions/m-999"
    request.method = "GET"

    exc = HTTPException(status_code=404, detail="Mission m-999 not found")

    with patch("app.main.logger") as mock_logger:
        response = await http_exception_handler(request, exc)

    assert isinstance(response, JSONResponse)
    assert response.status_code == 404
    body = response.body.decode("utf-8")
    assert "NOT_FOUND" in body
    assert "Mission m-999 not found" in body
    assert "404" in body

    # Verify structured logging
    mock_logger.error.assert_called_once()
    call_kwargs = mock_logger.error.call_args[1]
    log_extra = call_kwargs["extra"]
    assert log_extra["status_code"] == 404
    assert log_extra["error"] == "NOT_FOUND"
    assert log_extra["detail"] == "Mission m-999 not found"
    assert log_extra["request_path"] == "/api/v1/missions/m-999"
    assert log_extra["request_method"] == "GET"
    assert log_extra["mission_id"] == "m-999"


@pytest.mark.asyncio
async def test_http_exception_handler_409():
    """Test HTTPException handler returns ErrorResponse for 409."""
    request = MagicMock(spec=Request)
    request.url.path = "/api/v1/missions/m-123/decision"
    request.method = "POST"

    exc = HTTPException(status_code=409, detail="Cannot approve mission in DRAFT state")

    with patch("app.main.logger") as mock_logger:
        response = await http_exception_handler(request, exc)

    assert response.status_code == 409
    body = response.body.decode("utf-8")
    assert "INVALID_STATE" in body
    assert "Cannot approve mission in DRAFT state" in body

    # Verify logging
    mock_logger.error.assert_called_once()
    log_extra = mock_logger.error.call_args[1]["extra"]
    assert log_extra["status_code"] == 409
    assert log_extra["error"] == "INVALID_STATE"
    assert log_extra["mission_id"] == "m-123"


@pytest.mark.asyncio
async def test_http_exception_handler_503():
    """Test HTTPException handler returns ErrorResponse for 503."""
    request = MagicMock(spec=Request)
    request.url.path = "/api/v1/missions/m-456/timeline"
    request.method = "GET"

    exc = HTTPException(status_code=503, detail="Database connection unavailable")

    with patch("app.main.logger") as mock_logger:
        response = await http_exception_handler(request, exc)

    assert response.status_code == 503
    body = response.body.decode("utf-8")
    assert "SERVICE_UNAVAILABLE" in body
    assert "Database connection unavailable" in body

    log_extra = mock_logger.error.call_args[1]["extra"]
    assert log_extra["status_code"] == 503
    assert log_extra["error"] == "SERVICE_UNAVAILABLE"


@pytest.mark.asyncio
async def test_http_exception_handler_400():
    """Test HTTPException handler returns ErrorResponse for 400."""
    request = MagicMock(spec=Request)
    request.url.path = "/api/v1/missions/m-789/decision"
    request.method = "POST"

    exc = HTTPException(
        status_code=400,
        detail="Invalid decision value: must be APPROVE, REJECT, or REQUEST_SCENARIO"
    )

    with patch("app.main.logger") as mock_logger:
        response = await http_exception_handler(request, exc)

    assert response.status_code == 400
    body = response.body.decode("utf-8")
    assert "VALIDATION_ERROR" in body
    assert "Invalid decision value" in body

    log_extra = mock_logger.error.call_args[1]["extra"]
    assert log_extra["status_code"] == 400
    assert log_extra["error"] == "VALIDATION_ERROR"


# ---------------------------------------------------------------------------
# Test Global Exception Handler (500 errors)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_global_exception_handler_sanitizes_internal_errors():
    """Test global handler returns generic message for 500 errors (no internal details)."""
    request = MagicMock(spec=Request)
    request.url.path = "/api/v1/missions/m-123"
    request.method = "GET"

    # Simulate an internal exception
    exc = ValueError("Database connection string is invalid")

    with patch("app.main.logger") as mock_logger:
        response = await global_exception_handler(request, exc)

    assert response.status_code == 500
    body = response.body.decode("utf-8")
    
    # CRITICAL: internal exception message MUST NOT be exposed
    assert "Database connection string is invalid" not in body
    assert "INTERNAL_ERROR" in body
    assert "unexpected error occurred" in body
    assert "request ID:" in body

    # Verify structured logging (server-side)
    mock_logger.error.assert_called_once()
    log_call_args = mock_logger.error.call_args
    log_msg = log_call_args[0][0]
    log_kwargs = log_call_args[1]
    
    assert log_msg == "Unhandled exception"
    log_extra = log_kwargs["extra"]
    assert log_extra["status_code"] == 500
    assert log_extra["error"] == "INTERNAL_ERROR"
    assert log_extra["exception_type"] == "ValueError"
    assert log_extra["request_path"] == "/api/v1/missions/m-123"
    assert log_extra["request_method"] == "GET"
    assert "request_id" in log_extra
    
    # Verify exc_info is passed (traceback logged server-side)
    assert log_kwargs["exc_info"] == exc


@pytest.mark.asyncio
async def test_global_exception_handler_extracts_mission_id():
    """Test global handler extracts mission_id from path when available."""
    request = MagicMock(spec=Request)
    request.url.path = "/api/v1/missions/m-abc-123/scenarios"
    request.method = "GET"

    exc = RuntimeError("Unexpected error")

    with patch("app.main.logger") as mock_logger:
        response = await global_exception_handler(request, exc)

    assert response.status_code == 500

    log_extra = mock_logger.error.call_args[1]["extra"]
    assert log_extra["mission_id"] == "m-abc-123"


@pytest.mark.asyncio
async def test_global_exception_handler_no_mission_id():
    """Test global handler works without mission_id in path."""
    request = MagicMock(spec=Request)
    request.url.path = "/api/v1/health"
    request.method = "GET"

    exc = RuntimeError("Unexpected error")

    with patch("app.main.logger") as mock_logger:
        response = await global_exception_handler(request, exc)

    assert response.status_code == 500

    log_extra = mock_logger.error.call_args[1]["extra"]
    # mission_id should not be present when path doesn't contain it
    assert "mission_id" not in log_extra


@pytest.mark.asyncio
async def test_global_exception_handler_includes_request_id():
    """Test global handler includes a unique request_id for correlation."""
    request = MagicMock(spec=Request)
    request.url.path = "/api/v1/missions/m-xyz"
    request.method = "POST"

    exc = Exception("Internal failure")

    with patch("app.main.logger") as mock_logger:
        response = await global_exception_handler(request, exc)

    body = response.body.decode("utf-8")
    # Extract request ID from response
    assert "request ID:" in body

    log_extra = mock_logger.error.call_args[1]["extra"]
    request_id = log_extra["request_id"]
    assert request_id is not None
    assert len(request_id) > 0  # UUID format


# ---------------------------------------------------------------------------
# Test Logging Fields
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_error_handler_logging_includes_all_required_fields():
    """Test error handler logs all required structured fields."""
    request = MagicMock(spec=Request)
    request.url.path = "/api/v1/missions/m-full-log/decision"
    request.method = "POST"

    exc = HTTPException(status_code=409, detail="Invalid state transition")

    with patch("app.main.logger") as mock_logger:
        await http_exception_handler(request, exc)

    log_extra = mock_logger.error.call_args[1]["extra"]
    
    # Verify all required fields from requirements 1.9
    required_fields = [
        "status_code",
        "error",
        "detail",
        "request_path",
        "request_method",
        "mission_id"
    ]
    
    for field in required_fields:
        assert field in log_extra, f"Missing required log field: {field}"
    
    assert log_extra["status_code"] == 409
    assert log_extra["error"] == "INVALID_STATE"
    assert log_extra["detail"] == "Invalid state transition"
    assert log_extra["request_path"] == "/api/v1/missions/m-full-log/decision"
    assert log_extra["request_method"] == "POST"
    assert log_extra["mission_id"] == "m-full-log"
