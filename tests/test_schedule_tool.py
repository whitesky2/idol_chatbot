"""고정된 시각과 임시 DB에서 다음 일정 도구의 응답을 확인합니다."""

from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app.agents import tools as agent_tools
from app.db import connection as db_connection
from app.db.schedule_store import create_schedule

from .conftest import FakeGraph, FixtureDatabase


@pytest.mark.parametrize(
    ("include_future", "expected_reply"),
    [
        (True, "2026-12-30T13:00:00에 다음 라이브 (라이브) 일정이 있어요."),
        (False, "등록된 앞으로의 일정이 없습니다."),
    ],
)
def test_schedule_question_uses_nearest_future_schedule_for_target_idol(
    client: TestClient,
    fake_graph: FakeGraph,
    test_database: FixtureDatabase,
    monkeypatch: pytest.MonkeyPatch,
    include_future: bool,
    expected_reply: str,
) -> None:
    fixed_now = datetime(2026, 12, 30, 12, 0, 0, tzinfo=ZoneInfo("Asia/Seoul"))
    monkeypatch.setattr(
        agent_tools,
        "datetime",
        SimpleNamespace(now=lambda tz: fixed_now.astimezone(tz)),
    )

    connection = db_connection.open_connection()
    try:
        with connection:
            connection.execute("DELETE FROM schedules")
        create_schedule(connection, 1, "지난 일정", "라이브", "2026-12-30T11:59:00")
        if include_future:
            create_schedule(connection, 1, "다음 라이브", "라이브", "2026-12-30T13:00:00")
            create_schedule(connection, 1, "나중 라이브", "라이브", "2027-01-02T13:00:00")
        create_schedule(connection, 2, "다른 아이돌 일정", "라이브", "2026-12-30T12:30:00")
    finally:
        connection.close()

    schedule_tool = getattr(agent_tools.find_next_schedule, "func", None)
    assert callable(schedule_tool)

    def invoke_schedule(_input: dict[str, object], context: object) -> str:
        runtime = SimpleNamespace(context=context)
        return schedule_tool(runtime)

    fake_graph.invoke_handler = invoke_schedule

    response = client.post(
        "/idols/1/messages",
        headers={
            "Authorization": f"Bearer {test_database.fan_a_token}",
            "X-API-Key": "test-service-api-key",
        },
        json={"message": "다음 라이브 언제야?"},
    )

    assert response.status_code == 201
    assert response.json()["idol_reply"] == expected_reply
    assert fake_graph.invoke_count == 1
