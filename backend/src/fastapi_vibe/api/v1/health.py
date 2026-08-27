from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from fastapi_vibe.providers.llm_client import LLMClient, get_llm_client

router = APIRouter(tags=["health"])


@router.get("/health")
def get_health() -> dict[str, str]:
    return {"status": "healthy"}


@router.get("/ready", response_model=None)
def get_ready(llm_client: Annotated[LLMClient, Depends(get_llm_client)]) -> dict[str, str] | JSONResponse:
    if llm_client.is_ready():
        return {
            "status": "ready",
            "provider": "ollama",
            "model": llm_client.model_name,
        }

    return JSONResponse(
        status_code=503,
        content={
            "status": "unavailable",
            "provider": "ollama",
            "model": llm_client.model_name,
            "details": "Ollama is unavailable",
        },
    )
