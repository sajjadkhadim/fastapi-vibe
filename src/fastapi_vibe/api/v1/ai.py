import json
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from fastapi_vibe.providers.llm_client import LLMClient, get_llm_client
from fastapi_vibe.schemas.ai import ChatRequest, ChatResponse
from fastapi_vibe.services.ai_chat import ChatService

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/chat", response_model=ChatResponse)
def chat_with_ai(
    payload: ChatRequest,
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
) -> ChatResponse:
    service = ChatService(llm_client)
    return service.generate(payload.message)


@router.post("/chat/stream")
def chat_with_ai_stream(
    payload: ChatRequest,
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
) -> StreamingResponse:
    service = ChatService(llm_client)

    def stream() -> Iterator[str]:
        for chunk in service.stream_generate(payload.message):
            yield json.dumps({"message": chunk, "model": llm_client.model_name}) + "\n"

    return StreamingResponse(stream(), media_type="application/x-ndjson")
