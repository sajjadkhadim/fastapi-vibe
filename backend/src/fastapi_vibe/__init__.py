from fastapi_vibe.app import app, create_app


def main() -> None:
    import uvicorn

    uvicorn.run("fastapi_vibe.app:app", host="127.0.0.1", port=8000, reload=False)


__all__ = ["app", "create_app", "main"]
