from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from fastapi_vibe.errors.models import ErrorResponse


def _error_payload(error_code: str, message: str, details: Any = None) -> dict[str, Any]:
    return ErrorResponse(error_code=error_code, message=message, details=details).model_dump(mode="json")


async def request_validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    del request
    details: list[dict[str, str]] = []

    for error in exc.errors():
        location = list(error.get("loc", []))
        field = ".".join(str(part) for part in location if part not in {"body", "query", "path", "header"}) or "request"
        details.append({
            "field": field,
            "message": str(error.get("msg", "Validation error")),
        })

    payload = _error_payload("validation_error", "Request validation failed", details)
    return JSONResponse(status_code=422, content=payload)


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    del request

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
    headers = dict(exc.headers or {})
    return JSONResponse(status_code=exc.status_code, content=payload, headers=headers)


async def internal_server_error_handler(request: Request, exc: Exception) -> JSONResponse:
    del request
    del exc
    payload = _error_payload("internal_server_error", "An internal server error occurred", None)
    return JSONResponse(status_code=500, content=payload)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, request_validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, internal_server_error_handler)
