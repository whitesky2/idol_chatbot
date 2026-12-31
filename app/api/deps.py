"""요청에서 함께 쓰는 의존성입니다."""

import secrets
import sqlite3
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.schemas import AuthenticatedUser
from app.core.config import Settings
from app.db.connection import open_connection
from app.services import auth_service


def get_connection() -> Iterator[sqlite3.Connection]:
    """요청마다 DB 연결을 열고 응답이 끝난 뒤 닫습니다."""
    connection = open_connection()
    try:
        yield connection
    finally:
        connection.close()


ConnectionDep = Annotated[sqlite3.Connection, Depends(get_connection)]


def require_service_api_key(x_api_key: Annotated[str | None, Header()] = None) -> None:
    """모델 비용이 들거나 매니저 상태를 바꾸는 요청의 서비스 키를 확인합니다."""
    settings = Settings()
    if x_api_key is None or not secrets.compare_digest(x_api_key, settings.service_api_key):
        raise HTTPException(status_code=401, detail="서비스 API 키가 필요합니다.")


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    connection: ConnectionDep,
) -> AuthenticatedUser:
    """Bearer 토큰의 회원을 확인하고, 없거나 만료되면 401을 반환합니다."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="유효한 Bearer 토큰이 필요합니다.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = auth_service.find_user_for_token(connection, credentials.credentials)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="토큰이 없거나 유효하지 않거나 만료되었습니다.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return AuthenticatedUser(**user)


CurrentUserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]


def require_manager(current_user: CurrentUserDep) -> None:
    """매니저 역할이 아니면 403을 반환합니다."""
    if current_user.role != "manager":
        raise HTTPException(status_code=403, detail="매니저 권한이 필요합니다.")
