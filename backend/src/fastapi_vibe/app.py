import asyncio
import logging
import time
import uuid
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from fastapi_vibe.api.v1.router import api_router
from fastapi_vibe.core.config import APPLICATION_NAME, APPLICATION_VERSION, get_settings
from fastapi_vibe.core.logging import (
    configure_logging,
    reset_request_id,
    set_request_id,
)
from fastapi_vibe.db.session import init_db
from fastapi_vibe.errors import register_error_handlers

logger = logging.getLogger("fastapi_vibe.access")


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings)
    app = FastAPI(title=APPLICATION_NAME, version=APPLICATION_VERSION)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:8080",
            "http://127.0.0.1:8080",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def add_request_id_and_logging(request: Request, call_next):
        request_id = (
            request.headers.get("X-Request-ID")
            or request.headers.get("X-Correlation-ID")
            or uuid.uuid4().hex
        )
        request.state.request_id = request_id
        token = set_request_id(request_id)
        start = time.perf_counter()

        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = request_id

            if isinstance(response, StreamingResponse):
                original_iterator = response.body_iterator

                async def wrapped_body_iterator() -> AsyncIterator[bytes]:
                    try:
                        async for chunk in original_iterator:
                            yield chunk
                    finally:
                        duration_ms = round((time.perf_counter() - start) * 1000, 2)
                        logger.info(
                            "request_completed",
                            extra={
                                "request_id": request_id,
                                "method": request.method,
                                "path": request.url.path,
                                "status_code": response.status_code,
                                "duration_ms": duration_ms,
                            },
                        )

                response.body_iterator = wrapped_body_iterator()
                return response

            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.info(
                "request_completed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                },
            )
            return response
        finally:
            reset_request_id(token)

    @app.on_event("startup")
    async def startup() -> None:
        await init_db()

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        asyncio.run(init_db())

    register_error_handlers(app)
    app.include_router(api_router)
    return app


app = create_app()
