import logging
from contextvars import ContextVar

from fastapi_vibe.core.config import Settings

_REQUEST_ID: ContextVar[str] = ContextVar("request_id", default="")


def get_request_id() -> str:
    return _REQUEST_ID.get() or "-"


def set_request_id(request_id: str) -> object:
    return _REQUEST_ID.set(request_id)


def reset_request_id(token: object) -> None:
    _REQUEST_ID.reset(token)


class RequestIDFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = get_request_id()
        return True


def configure_logging(settings: Settings) -> None:
    level_name = settings.log_level.upper()
    level = getattr(logging, level_name, None)
    if not isinstance(level, int):
        raise ValueError(f"Unsupported log level: {settings.log_level!r}")

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    if not any(isinstance(filter_obj, RequestIDFilter) for filter_obj in root_logger.filters):
        root_logger.addFilter(RequestIDFilter())

    access_logger = logging.getLogger("fastapi_vibe.access")
    access_logger.setLevel(level)
    access_logger.propagate = False
    if not access_logger.handlers:
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)s %(name)s request_id=%(request_id)s %(message)s"
            )
        )
        access_logger.addHandler(stream_handler)
