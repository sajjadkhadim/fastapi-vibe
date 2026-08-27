from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from fastapi_vibe.core.config import APPLICATION_NAME, APPLICATION_VERSION, get_settings

router = APIRouter(prefix="/system", tags=["system"])


class SystemInfoResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    application_name: str
    application_version: str
    environment: str


@router.get("/info", response_model=SystemInfoResponse)
def get_system_info() -> SystemInfoResponse:
    settings = get_settings()
    return SystemInfoResponse(
        application_name=APPLICATION_NAME,
        application_version=APPLICATION_VERSION,
        environment=settings.environment,
    )
