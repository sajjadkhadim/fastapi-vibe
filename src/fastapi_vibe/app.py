from fastapi import FastAPI

from fastapi_vibe.api.v1.router import api_router
from fastapi_vibe.core.config import APPLICATION_NAME, APPLICATION_VERSION
from fastapi_vibe.errors import register_error_handlers


def create_app() -> FastAPI:
    app = FastAPI(title=APPLICATION_NAME, version=APPLICATION_VERSION)
    register_error_handlers(app)
    app.include_router(api_router)
    return app


app = create_app()
