from fastapi import FastAPI

from fastapi_vibe.api.v1.router import api_router


def create_app() -> FastAPI:
    app = FastAPI(title="fastapi-vibe")
    app.include_router(api_router)
    return app


app = create_app()
