"""Docker 배포 전에 정한 인증과 매니저 비밀번호 동작을 확인합니다."""

import sqlite3

from fastapi.testclient import TestClient

from app.db.connection import open_connection
from app.services import auth_service

from .conftest import FixtureDatabase


def test_manager_schedule_request_without_service_key_is_rejected(
    client: TestClient,
    test_database: FixtureDatabase,
) -> None:
    with sqlite3.connect(test_database.path) as connection:
        before = connection.execute("SELECT COUNT(*) FROM schedules").fetchone()[0]

    response = client.post(
        "/manager/schedules",
        headers={"Authorization": f"Bearer {test_database.manager_token}"},
        json={
            "idol_id": 1,
            "title": "키 없는 요청",
            "kind": "팬미팅",
            "starts_at": "2030-04-03T20:00:00",
        },
    )

    with sqlite3.connect(test_database.path) as connection:
        after = connection.execute("SELECT COUNT(*) FROM schedules").fetchone()[0]
    assert response.status_code == 401
    assert after == before


def test_old_manager_password_stops_working_after_configured_password_sync(
    test_database: FixtureDatabase,
) -> None:
    auth_service.ensure_manager_account("replacement-manager-password")
    connection = open_connection()
    try:
        old_password_login = auth_service.login(connection, "manager", "manager1234")
        configured_password_login = auth_service.login(connection, "manager", "replacement-manager-password")
    finally:
        connection.close()

    assert old_password_login is None
    assert configured_password_login is not None
    assert configured_password_login["role"] == "manager"
