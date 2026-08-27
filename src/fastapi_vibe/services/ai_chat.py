from collections.abc import Iterator

from sqlalchemy.ext.asyncio import AsyncSession

from fastapi_vibe.db.models import ChatMessage
from fastapi_vibe.providers.llm_client import LLMClient
from fastapi_vibe.schemas.ai import ChatResponse


class ChatService:
    def __init__(self, llm_client: LLMClient) -> None:
        self._llm_client = llm_client

    async def generate(
        self,
        message: str,
        *,
        session: AsyncSession | None = None,
        user_subject: str | None = None,
    ) -> ChatResponse:
        response_text = self._llm_client.generate(message)

        if session is not None and user_subject:
            chat_message = ChatMessage(
                user_subject=user_subject,
                prompt=message,
                response=response_text,
                model=self._llm_client.model_name,
            )
            session.add(chat_message)

        return ChatResponse(message=response_text, model=self._llm_client.model_name)

    def stream_generate(self, message: str) -> Iterator[str]:
        yield from self._llm_client.stream_generate(message)
