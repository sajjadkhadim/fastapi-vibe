import logging

logger = logging.getLogger("fastapi_vibe.access")


async def record_ai_audit(
    *,
    request_id: str,
    operation: str,
    status: str,
    duration_ms: float,
) -> None:
    safe_duration = round(float(duration_ms), 2)
    payload = {
        "request_id": request_id,
        "operation": operation,
        "status": status,
        "duration_ms": safe_duration,
    }

    try:
        logger.info("ai_audit", extra=payload)
    except Exception:
        logger.exception(
            "ai_audit_failed",
            extra={
                "request_id": request_id,
                "operation": operation,
                "status": status,
                "duration_ms": safe_duration,
            },
        )
