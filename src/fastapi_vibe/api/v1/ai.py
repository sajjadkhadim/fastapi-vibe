import json
import logging
import time
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi_vibe.core.logging import get_request_id
from fastapi_vibe.core.security import get_current_user
from fastapi_vibe.db.session import get_db
from fastapi_vibe.errors.llm import LLMError
from fastapi_vibe.providers.llm_client import LLMClient, get_llm_client
from fastapi_vibe.schemas.ai import ChatRequest, ChatResponse
from fastapi_vibe.services import background as background_service
from fastapi_vibe.services.ai_chat import ChatService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/chat", response_model=ChatResponse)
async def chat_with_ai(
    payload: ChatRequest,
    user: Annotated[dict[str, object], Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db)],
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
    background_tasks: BackgroundTasks,
) -> ChatResponse:
    service = ChatService(llm_client)
    user_subject = str(user.get("sub", "anonymous"))
    start = time.perf_counter()
    response = await service.generate(payload.message, session=session, user_subject=user_subject)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    background_tasks.add_task(
        background_service.record_ai_audit,
        request_id=get_request_id(),
        operation="chat",
        status="success",
        duration_ms=duration_ms,
    )
    return response


@router.post("/chat/stream")
def chat_with_ai_stream(
    request: Request,
    payload: ChatRequest,
    _: Annotated[dict[str, object], Depends(get_current_user)],
    llm_client: Annotated[LLMClient, Depends(get_llm_client)],
    background_tasks: BackgroundTasks,
) -> StreamingResponse:
    service = ChatService(llm_client)
    request.state.ai_stream_status = "running"
    request_id = get_request_id()
    start = time.perf_counter()

    def stream() -> Iterator[str]:
        try:
            for chunk in service.stream_generate(payload.message):
                yield json.dumps({"message": chunk, "model": llm_client.model_name}) + "\n"
            request.state.ai_stream_status = "success"
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            background_tasks.add_task(
                background_service.record_ai_audit,
                request_id=request_id,
                operation="chat_stream",
                status="success",
                duration_ms=duration_ms,
            )
        except LLMError as exc:
            request.state.ai_stream_status = "error"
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
