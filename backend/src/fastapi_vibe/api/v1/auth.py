import secrets

from fastapi import APIRouter, HTTPException, status

from fastapi_vibe.core.config import get_settings
from fastapi_vibe.core.security import create_access_token
from fastapi_vibe.schemas.auth import TokenRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


def _is_valid_credentials(username: str, password: str) -> bool:
    settings = get_settings()
    expected_username = settings.auth_username.strip()
    expected_password = settings.auth_password.get_secret_value().strip()

    return (
        secrets.compare_digest(username.strip(), expected_username)
        and secrets.compare_digest(password.strip(), expected_password)
    )


@router.post("/token", response_model=TokenResponse)
def login_for_access_token(payload: TokenRequest) -> TokenResponse:
    if not _is_valid_credentials(payload.username, payload.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(subject=payload.username.strip())
    return TokenResponse(access_token=access_token, token_type="bearer")
