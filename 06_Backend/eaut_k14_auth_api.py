from __future__ import annotations

from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
    Request,
)

from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)

from pydantic import BaseModel, Field

from .eaut_k14_auth_core import (
    AuthIdentity,
    authenticate_account,
)

from .eaut_k14_sessions import (
    SESSION_TTL_SECONDS,
    get_session_identity,
    issue_session,
    revoke_session,
)


from .eaut_k14_login_limits import (
    reserve_login_attempt,
    reset_account_ip_limit,
)


class LoginRequest(BaseModel):
    user_id: str = Field(
        min_length=1,
        max_length=64,
    )

    password: str = Field(
        min_length=1,
        max_length=256,
    )


def create_auth_router(
    *,
    database_path: Path | None = None,
) -> APIRouter:

    auth_router = APIRouter(
        prefix="/api/k14/auth",
        tags=["K14 Authentication"],
    )

    bearer = HTTPBearer(auto_error=False)

    def unauthorized() -> HTTPException:
        return HTTPException(
            status_code=401,
            detail="Unauthorized",
            headers={
                "WWW-Authenticate": "Bearer",
                "Cache-Control": "no-store",
            },
        )

    def current_identity(
        credentials: (
            HTTPAuthorizationCredentials | None
        ) = Depends(bearer),
    ) -> AuthIdentity:

        if (
            credentials is None
            or not credentials.credentials
        ):
            raise unauthorized()

        identity = get_session_identity(
            credentials.credentials,
            database_path=database_path,
        )

        if identity is None:
            raise unauthorized()

        return identity

    @auth_router.post("/login")
    def login(
        payload: LoginRequest,
        response: Response,
        request: Request,
    ):
        client_ip = (
            request.client.host
            if request.client
            else "unknown"
        )

        retry_after = reserve_login_attempt(
            payload.user_id,
            client_ip,
            database_path=database_path,
        )

        if retry_after > 0:
            raise HTTPException(
                status_code=429,
                detail="Too many login attempts",
                headers={
                    "Retry-After": str(retry_after),
                    "Cache-Control": "no-store",
                },
            )

        identity = authenticate_account(
            payload.user_id,
            payload.password,
            database_path=database_path,
        )

        if identity is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid credentials",
                headers={
                    "WWW-Authenticate": "Bearer",
                    "Cache-Control": "no-store",
                },
            )

        token = issue_session(
            identity,
            database_path=database_path,
        )

        reset_account_ip_limit(
            payload.user_id,
            client_ip,
            database_path=database_path,
        )

        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"

        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": SESSION_TTL_SECONDS,
            "user_id": identity.user_id,
            "role": identity.role,
        }

    @auth_router.get("/me")
    def me(
        response: Response,
        identity: AuthIdentity = Depends(
            current_identity
        ),
    ):
        response.headers["Cache-Control"] = "no-store"

        return {
            "user_id": identity.user_id,
            "role": identity.role,
        }

    @auth_router.post("/logout")
    def logout(
        response: Response,
        credentials: (
            HTTPAuthorizationCredentials | None
        ) = Depends(bearer),
        identity: AuthIdentity = Depends(
            current_identity
        ),
    ):
        if credentials is None:
            raise unauthorized()

        revoked = revoke_session(
            credentials.credentials,
            database_path=database_path,
        )

        if not revoked:
            raise unauthorized()

        response.headers["Cache-Control"] = "no-store"

        return {
            "status": "logged_out",
        }

    return auth_router


router = create_auth_router()