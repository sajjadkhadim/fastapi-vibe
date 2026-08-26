import json
import logging
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from fastapi_vibe.core.security import get_current_user
from fastapi_vibe.errors.llm import LLMError
from fastapi_vibe.providers.llm_client import LLMClient, get_llm_client
from fastapi_vibe.schemas.ai import ChatRequest, ChatResponse
from fastapi_vibe.services.ai_chat import ChatService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/chat", response_model=ChatResponse)
def chat_with_ai(
    payload: ChatRequest,
    _: Annotated[dict[str, object], Depends(get_current_user)],
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
) -> ChatResponse:
    service = ChatService(llm_client)
    return service.generate(payload.message)


@router.post("/chat/stream")
def chat_with_ai_stream(
    payload: ChatRequest,
    _: Annotated[dict[str, object], Depends(get_current_user)],
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
) -> StreamingResponse:
    service = ChatService(llm_client)

    def stream() -> Iterator[str]:
        try:
            for chunk in service.stream_generate(payload.message):
                yield json.dumps({"message": chunk, "model": llm_client.model_name}) + "\n"
        except LLMError as exc:
            logger.warning(
                "LLM streaming failed after response started",
                extra={
                    "provider": llm_client.model_name,
                    "exception_type": type(exc).__name__,
                },
            )
            yield json.dumps({
                "error_code": exc.error_code,
                "message": exc.message,
                "details": None,
            }) + "\n"

    return StreamingResponse(stream(), media_type="application/x-ndjson")
