class LLMError(Exception):
    error_code = "LLM_ERROR"

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class LLMTimeoutError(LLMError):
    error_code = "LLM_TIMEOUT"


class LLMProviderUnavailableError(LLMError):
    error_code = "LLM_PROVIDER_UNAVAILABLE"


class LLMUpstreamError(LLMError):
    error_code = "LLM_UPSTREAM_ERROR"


class LLMInvalidResponseError(LLMError):
    error_code = "LLM_INVALID_RESPONSE"


__all__ = [
    "LLMError",
    "LLMTimeoutError",
    "LLMProviderUnavailableError",
    "LLMUpstreamError",
    "LLMInvalidResponseError",
]
