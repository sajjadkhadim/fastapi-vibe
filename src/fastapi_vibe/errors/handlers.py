from typing import Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from fastapi_vibe.errors.llm import (
    LLMError,
    LLMInvalidResponseError,
    LLMProviderUnavailableError,
    LLMTimeoutError,
    LLMUpstreamError,
)
from fastapi_vibe.errors.models import ErrorResponse


def _error_payload(error_code: str, message: str, details: Any = None) -> dict[str, Any]:
    return ErrorResponse(error_code=error_code, message=message, details=details).model_dump(mode="json")


def _response_headers(request: Request, extra_headers: dict[str, str] | None = None) -> dict[str, str]:
    headers = dict(extra_headers or {})
    request_id = getattr(request.state, "request_id", None)
    if request_id:
        headers.setdefault("X-Request-ID", request_id)
    return headers


async def request_validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    details: list[dict[str, str]] = []

    for error in exc.errors():
        location = list(error.get("loc", []))
        field = ".".join(str(part) for part in location if part not in {"body", "query", "path", "header"}) or "request"
        details.append({
            "field": field,
            "message": str(error.get("msg", "Validation error")),
        })

    payload = _error_payload("validation_error", "Request validation failed", details)
    return JSONResponse(status_code=422, content=payload, headers=_response_headers(request))


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    if isinstance(exc.detail, str):
        message = exc.detail
        details = None
    elif isinstance(exc.detail, (dict, list)):
        message = "HTTP error"
        details = exc.detail
    else:
        message = "HTTP error"
        details = None

    payload = _error_payload("http_error", message, details)
    headers = _response_headers(request, dict(exc.headers or {}))
    return JSONResponse(status_code=exc.status_code, content=payload, headers=headers)


async def llm_error_handler(request: Request, exc: LLMError) -> JSONResponse:
    status_map: dict[type[LLMError], int] = {
        LLMTimeoutError: status.HTTP_504_GATEWAY_TIMEOUT,
        LLMProviderUnavailableError: status.HTTP_503_SERVICE_UNAVAILABLE,
        LLMUpstreamError: status.HTTP_502_BAD_GATEWAY,
        LLMInvalidResponseError: status.HTTP_502_BAD_GATEWAY,
    }

    payload = _error_payload(exc.error_code, exc.message, None)
    return JSONResponse(
        status_code=status_map.get(type(exc), status.HTTP_500_INTERNAL_SERVER_ERROR),
        content=payload,
        headers=_response_headers(request),
    )


async def internal_server_error_handler(request: Request, exc: Exception) -> JSONResponse:
    del exc
    payload = _error_payload("internal_server_error", "An internal server error occurred", None)
    return JSONResponse(status_code=500, content=payload, headers=_response_headers(request))


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, request_validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(LLMError, llm_error_handler)
    app.add_exception_handler(Exception, internal_server_error_handler)
