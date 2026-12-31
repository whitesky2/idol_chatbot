"""버추얼 아이돌 API 앱의 시작점입니다."""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.agents.registry import create_registry
from app.api import auth, conversations, idols, manager, memories, schedules
from app.core.config import PHOTOS_DIR, PROFILES_DIR, Settings
from app.db.connection import open_connection
from app.db.init_db import initialize_database
from app.services.auth_service import ensure_manager_account


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """앱 시작 때 테이블과 초기 데이터를 준비합니다."""
    settings = Settings()
    initialize_database()
    ensure_manager_account(settings.manager_password)
    connection = open_connection()
    try:
        app.state.agent_registry = create_registry(settings, connection)
    finally:
        connection.close()
    PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title="버추얼 아이돌 챗봇 API", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    """프록시와 배포 환경에서 사용할 상태 확인 응답입니다."""
    return {"status": "ok"}


@app.get("/version")
def version() -> dict[str, str]:
    """실행 이미지에 고정된 커밋과 배포 시각을 돌려줍니다."""
    settings = Settings()
    return {"git_sha": settings.git_sha, "deployed_at": settings.deployed_at}


app.include_router(idols.router)
app.include_router(schedules.router)
app.include_router(auth.router)
app.include_router(memories.router)
app.include_router(conversations.router)
app.include_router(manager.router)
app.mount("/profiles", StaticFiles(directory=PROFILES_DIR), name="profiles")
app.mount(
    "/photos",
    StaticFiles(directory=PHOTOS_DIR, check_dir=False),
    name="photos",
)
