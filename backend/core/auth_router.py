from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from backend.core.config import settings
from backend.core.local_auth import (
    SESSION_COOKIE_NAME,
    LocalAuthManager,
    extract_session_token,
    generate_local_key,
    get_local_auth_manager,
)
from backend.core.workspaces import WorkspaceManager, get_workspace_manager

router = APIRouter(prefix="/api/v1/auth", tags=["Bloqueo Local"])


class AuthSetupRequest(BaseModel):
    mode: Literal["password", "generated_key"] = "password"
    password: str | None = Field(default=None, max_length=256)
    session_timeout_minutes: int = Field(default=30, ge=5, le=480)


class AuthUnlockRequest(BaseModel):
    secret: str = Field(..., min_length=1, max_length=256)


def _auth_dep(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> LocalAuthManager:
    return get_local_auth_manager(manager)


def _set_session_cookie(response: Response, token: str, timeout_minutes: int) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        path="/",
        max_age=timeout_minutes * 60,
    )


@router.get("/status")
def auth_status(
    request: Request,
    auth: Annotated[LocalAuthManager, Depends(_auth_dep)],
):
    token = extract_session_token(request)
    configured = auth.is_configured()
    unlocked = (not settings.auth_enabled) or (configured and auth.validate_session(token))
    return {
        "auth_enabled": settings.auth_enabled,
        "configured": configured,
        "unlocked": unlocked,
        "session_timeout_minutes": auth.get_timeout_minutes(),
    }


@router.post("/setup", status_code=201)
def auth_setup(
    payload: AuthSetupRequest,
    response: Response,
    auth: Annotated[LocalAuthManager, Depends(_auth_dep)],
):
    if auth.is_configured():
        raise HTTPException(status_code=409, detail="La contraseña maestra ya está configurada.")

    generated_key: str | None = None
    if payload.mode == "generated_key":
        generated_key = generate_local_key()
        secret = generated_key
    else:
        secret = (payload.password or "").strip()
        if len(secret) < 8:
            raise HTTPException(
                status_code=422,
                detail="La contraseña maestra debe tener al menos 8 caracteres.",
            )

    token = auth.setup(secret, timeout_minutes=payload.session_timeout_minutes)
    _set_session_cookie(response, token, auth.get_timeout_minutes())
    result = {
        "configured": True,
        "unlocked": True,
        "token": token,
        "session_timeout_minutes": auth.get_timeout_minutes(),
    }
    if generated_key is not None:
        result["generated_key"] = generated_key
    return result


@router.post("/unlock")
def auth_unlock(
    payload: AuthUnlockRequest,
    response: Response,
    auth: Annotated[LocalAuthManager, Depends(_auth_dep)],
):
    if not auth.is_configured():
        raise HTTPException(status_code=400, detail="Primero debes configurar una contraseña maestra.")
    token = auth.unlock(payload.secret.strip())
    if token is None:
        raise HTTPException(status_code=401, detail="Contraseña o llave local incorrecta.")
    _set_session_cookie(response, token, auth.get_timeout_minutes())
    return {
        "configured": True,
        "unlocked": True,
        "token": token,
        "session_timeout_minutes": auth.get_timeout_minutes(),
    }


@router.post("/lock")
def auth_lock(
    request: Request,
    response: Response,
    auth: Annotated[LocalAuthManager, Depends(_auth_dep)],
):
    token = extract_session_token(request)
    auth.revoke_session(token)
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return {"unlocked": False}
