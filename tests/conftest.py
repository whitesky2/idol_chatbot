"""대화 API 테스트에서 함께 쓰는 임시 DB와 가짜 에이전트입니다."""

from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from app.agents.registry import AgentRegistry, IdolAgent
from app.agents.tools import AgentContext
from app.core import deps
from app.core.security import hash_access_token, hash_password
from app.db import connection as db_connection
from app.db.init_db import initialize_database
from app.db.user_store import create_session, create_user
from app.main import app


@dataclass(frozen=True)
class FixtureDatabase:
    path: Path
    fan_a_id: int
    fan_b_id: int
    fan_a_token: str
    fan_b_token: str
    manager_token: str


class FakeGraph:
    """실제 모델 없이 고정 응답을 주고 호출 수를 기록합니다."""

    def __init__(self) -> None:
        self.invoke_count = 0
        self.astream_count = 0
        self.reply = "안녕, 반가워!"
        self.invoke_handler: Callable[[dict[str, Any], AgentContext], str] | None = None
        self.invoke_messages: list[Any] | None = None
        self.stream_parts: list[dict[str, Any]] = []

    def invoke(self, input: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        self.invoke_count += 1
        context = kwargs.get("context")
        if self.invoke_handler is not None:
            assert isinstance(context, AgentContext)
            reply = self.invoke_handler(input, context)
        else:
            reply = self.reply
        if self.invoke_messages is not None:
            return {"messages": self.invoke_messages}
        return {"messages": [AIMessage(content=reply)]}

    async def astream(self, input: dict[str, Any], **kwargs: Any) -> AsyncIterator[dict[str, Any]]:
        self.astream_count += 1
        for part in self.stream_parts:
            yield part


@pytest.fixture
def test_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FixtureDatabase:
    path = tmp_path / "test-idol.sqlite3"
    monkeypatch.setattr(db_connection, "APP_DATA_DIR", tmp_path)
    monkeypatch.setattr(db_connection, "DB_PATH", path)
    initialize_database()

    connection = db_connection.open_connection()
    try:
        fan_a_id = create_user(connection, "fan_a", "unused-test-hash", "별빛팬 A", "fan")
        fan_b_id = create_user(connection, "fan_b", "unused-test-hash", "별빛팬 B", "fan")
        manager_id = create_user(
            connection,
            "manager",
            hash_password("configured-manager-password"),
            "매니저",
            "manager",
        )
        fan_a_token = "test-token-fan-a"
        fan_b_token = "test-token-fan-b"
        manager_token = "test-token-manager"
        expires_at = 4_102_444_800
        create_session(connection, hash_access_token(fan_a_token), fan_a_id, expires_at)
        create_session(connection, hash_access_token(fan_b_token), fan_b_id, expires_at)
        create_session(connection, hash_access_token(manager_token), manager_id, expires_at)
    finally:
        connection.close()

    return FixtureDatabase(path, fan_a_id, fan_b_id, fan_a_token, fan_b_token, manager_token)


@pytest.fixture
def fake_graph() -> FakeGraph:
    return FakeGraph()


@pytest.fixture
def client(
    test_database: FixtureDatabase,
    fake_graph: FakeGraph,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[TestClient]:
    del test_database
    monkeypatch.setenv("UPSTAGE_API_KEY", "test-upstage-key")
    monkeypatch.setenv("SERVICE_API_KEY", "test-service-api-key")
    monkeypatch.setenv("MANAGER_PASSWORD", "test-manager-password")
    registry = AgentRegistry(
        agents={1: IdolAgent(profile_image="test-profile.png", graph=fake_graph)},
        codex_timeout_seconds=1,
    )

    @asynccontextmanager
    async def test_lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield

    monkeypatch.setattr(app.router, "lifespan_context", test_lifespan)
    app.dependency_overrides.clear()
    app.dependency_overrides[deps.get_agent_registry] = lambda: registry
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
