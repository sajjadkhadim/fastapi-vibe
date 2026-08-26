from collections.abc import Iterator

from fastapi_vibe.providers.llm_client import LLMClient
from fastapi_vibe.schemas.ai import ChatResponse


class ChatService:
    def __init__(self, llm_client: LLMClient) -> None:
        self._llm_client = llm_client

    def generate(self, message: str) -> ChatResponse:
        response_text = self._llm_client.generate(message)
        return ChatResponse(message=response_text, model=self._llm_client.model_name)

    def stream_generate(self, message: str) -> Iterator[str]:
        yield from self._llm_client.stream_generate(message)
