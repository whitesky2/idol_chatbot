"""대화 API의 거절, 저장, SSE 계약을 확인합니다."""

import json
import sqlite3
from typing import Any

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, AIMessageChunk, ToolMessage

from .conftest import FakeGraph, FixtureDatabase

_SYNC_PATH = "/idols/1/messages"
_STREAM_PATH = "/idols/1/messages/stream"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _stored_rows(test_database: FixtureDatabase, user_id: int) -> list[sqlite3.Row]:
    connection = sqlite3.connect(test_database.path)
    connection.row_factory = sqlite3.Row
    try:
        return connection.execute(
            """SELECT user_id, idol_id, user_message, idol_reply, photo_url
               FROM conversations WHERE user_id = ? ORDER BY message_id""",
            (user_id,),
        ).fetchall()
    finally:
        connection.close()


def _parse_sse(body: str) -> list[tuple[str, dict[str, Any]]]:
    events: list[tuple[str, dict[str, Any]]] = []
    name: str | None = None
    for line in body.splitlines():
        if line.startswith("event: "):
            name = line.removeprefix("event: ")
        elif line.startswith("data: ") and name is not None:
            data = json.loads(line.removeprefix("data: "))
            assert isinstance(data, dict)
            events.append((name, data))
            name = None
    return events


@pytest.mark.parametrize("path", [_SYNC_PATH, _STREAM_PATH])
def test_message_endpoints_reject_missing_auth_without_graph_call(
    client: TestClient,
    fake_graph: FakeGraph,
    path: str,
) -> None:
    response = client.post(path, json={"message": "안녕"})

    assert response.status_code == 401
    assert fake_graph.invoke_count == 0
    assert fake_graph.astream_count == 0


@pytest.mark.parametrize("path", ["/idols/999/messages", "/idols/999/messages/stream"])
def test_message_endpoints_reject_unknown_idol_without_graph_call(
    client: TestClient,
    fake_graph: FakeGraph,
    test_database: FixtureDatabase,
    path: str,
) -> None:
    response = client.post(path, headers=_auth(test_database.fan_a_token), json={"message": "안녕"})

    assert response.status_code == 404
    assert fake_graph.invoke_count == 0
    assert fake_graph.astream_count == 0


@pytest.mark.parametrize(
    ("path", "message"),
    [
        (_SYNC_PATH, ""),
        (_SYNC_PATH, "   "),
        (_STREAM_PATH, ""),
        (_STREAM_PATH, "   "),
    ],
)
def test_message_endpoints_reject_blank_text_without_graph_call(
    client: TestClient,
    fake_graph: FakeGraph,
    test_database: FixtureDatabase,
    path: str,
    message: str,
) -> None:
    response = client.post(path, headers=_auth(test_database.fan_a_token), json={"message": message})

    assert response.status_code == 422
    assert fake_graph.invoke_count == 0
    assert fake_graph.astream_count == 0


def test_sync_message_is_saved_and_only_visible_to_its_fan(
    client: TestClient,
    fake_graph: FakeGraph,
    test_database: FixtureDatabase,
) -> None:
    fake_graph.reply = "오늘도 반가워!"

    response = client.post(_SYNC_PATH, headers=_auth(test_database.fan_a_token), json={"message": "안녕"})

    assert response.status_code == 201
    assert response.json()["user_message"] == "안녕"
    assert response.json()["idol_reply"] == "오늘도 반가워!"
    assert fake_graph.invoke_count == 1
    rows = _stored_rows(test_database, test_database.fan_a_id)
    assert len(rows) == 1
    assert rows[0]["idol_id"] == 1
    assert rows[0]["user_message"] == "안녕"
    assert rows[0]["idol_reply"] == "오늘도 반가워!"

    owner_history = client.get(_SYNC_PATH, headers=_auth(test_database.fan_a_token))
    other_fan_history = client.get(_SYNC_PATH, headers=_auth(test_database.fan_b_token))
    assert owner_history.status_code == 200
    assert owner_history.json()[0]["user_message"] == "안녕"
    assert other_fan_history.status_code == 200
    assert other_fan_history.json() == []


def test_greeting_stream_has_text_then_done_and_saves_turn(
    client: TestClient,
    fake_graph: FakeGraph,
    test_database: FixtureDatabase,
) -> None:
    fake_graph.stream_parts = [
        {"type": "messages", "data": (AIMessageChunk(content="안녕, 반가워!"), {})},
    ]

    response = client.post(_STREAM_PATH, headers=_auth(test_database.fan_a_token), json={"message": "안녕"})

    assert response.status_code == 200
    events = _parse_sse(response.text)
    assert events[-1][0] == "done"
    assert all(name == "text" for name, _ in events[:-1])
    assert "".join(str(data["text"]) for name, data in events if name == "text") == "안녕, 반가워!"
    assert events[-1] == ("done", {"photo_url": None})
    assert fake_graph.astream_count == 1
    rows = _stored_rows(test_database, test_database.fan_a_id)
    assert len(rows) == 1
    assert rows[0]["user_message"] == "안녕"
    assert rows[0]["idol_reply"] == "안녕, 반가워!"
    assert rows[0]["photo_url"] is None

    other_fan_history = client.get(_SYNC_PATH, headers=_auth(test_database.fan_b_token))
    assert other_fan_history.json() == []


def test_photo_request_stream_returns_status_text_and_photo_url(
    client: TestClient,
    fake_graph: FakeGraph,
    test_database: FixtureDatabase,
) -> None:
    fake_graph.stream_parts = [
        {
            "type": "updates",
            "data": {
                "agent": {
                    "messages": [
                        AIMessage(
                            content="",
                            tool_calls=[
                                {
                                    "name": "send_photo",
                                    "args": {"scene": "창가에서 손을 흔드는 장면"},
                                    "id": "photo-call-1",
                                    "type": "tool_call",
                                }
                            ],
                        ),
                        ToolMessage(
                            content=json.dumps({"photo_url": "/photos/test-image.png"}),
                            tool_call_id="photo-call-1",
                            name="send_photo",
                        ),
                    ]
                }
            },
        },
        {"type": "messages", "data": (AIMessageChunk(content="사진 보냈어!"), {})},
    ]

    response = client.post(_STREAM_PATH, headers=_auth(test_database.fan_a_token), json={"message": "사진 보내줘"})

    assert response.status_code == 200
    events = _parse_sse(response.text)
    assert events[0][0] == "status"
    assert events[-1][0] == "done"
    assert all(name == "text" for name, _ in events[1:-1])
    assert events[0] == ("status", {"message": "사진을 그리고 있습니다"})
    assert "".join(str(data["text"]) for name, data in events if name == "text") == "사진 보냈어!"
    assert events[-1] == ("done", {"photo_url": "/photos/test-image.png"})
    rows = _stored_rows(test_database, test_database.fan_a_id)
    assert len(rows) == 1
    assert rows[0]["photo_url"] == "/photos/test-image.png"


def test_history_returns_auth_not_found_and_empty_results(
    client: TestClient,
    test_database: FixtureDatabase,
) -> None:
    unauthenticated = client.get(_SYNC_PATH)
    unknown_idol = client.get("/idols/999/messages", headers=_auth(test_database.fan_a_token))
    empty_history = client.get(_SYNC_PATH, headers=_auth(test_database.fan_a_token))

    assert unauthenticated.status_code == 401
    assert unknown_idol.status_code == 404
    assert empty_history.status_code == 200
    assert empty_history.json() == []


def test_off_topic_message_is_saved_without_tool_activity(
    client: TestClient,
    fake_graph: FakeGraph,
    test_database: FixtureDatabase,
) -> None:
    fake_graph.reply = "그건 잘 모르겠어. 오늘은 우리 이야기할까?"

    response = client.post(
        _SYNC_PATH,
        headers=_auth(test_database.fan_a_token),
        json={"message": "서울 지하철 노선을 전부 알려줘"},
    )

    assert response.status_code == 201
    assert response.json()["idol_reply"] == "그건 잘 모르겠어. 오늘은 우리 이야기할까?"
    assert fake_graph.invoke_count == 1
    rows = _stored_rows(test_database, test_database.fan_a_id)
    assert rows[0]["user_message"] == "서울 지하철 노선을 전부 알려줘"
    assert rows[0]["idol_reply"] == "그건 잘 모르겠어. 오늘은 우리 이야기할까?"
