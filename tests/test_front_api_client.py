"""Streamlit API 클라이언트의 서비스 키와 SSE 오류 처리를 확인합니다."""

import json
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import httpx
import pytest

from front import api_client


def test_api_client_imports_when_streamlit_front_directory_shadows_app_package() -> None:
    project_dir = Path(__file__).resolve().parents[1]
    environment = os.environ.copy()
    environment["SERVICE_API_KEY"] = "test-service-key"
    environment["API_URL"] = "http://api.test"
    result = subprocess.run(
        [sys.executable, "-c", "import sys; sys.path.insert(0, 'front'); import api_client"],
        cwd=project_dir,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )

    assert result.returncode == 0, result.stderr


def test_json_request_sends_service_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    def fake_request(method: str, url: str, **kwargs: Any) -> httpx.Response:
        seen.update(method=method, url=url, headers=kwargs["headers"])
        return httpx.Response(200, json={"ok": True})

    monkeypatch.setattr(api_client, "API_BASE_URL", "http://api.test")
    monkeypatch.setattr(api_client, "SERVICE_API_KEY", "test-service-key", raising=False)
    monkeypatch.setattr(api_client.httpx, "request", fake_request)

    result = api_client.request("GET", "/health")

    assert result == {"ok": True}
    assert seen["headers"]["X-API-Key"] == "test-service-key"


def test_stream_request_reads_json_error_before_raising_api_error(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    @contextmanager
    def fake_stream(method: str, url: str, **kwargs: Any):
        seen.update(method=method, url=url, headers=kwargs["headers"])
        payload = json.dumps({"detail": "서비스 API 키가 필요합니다."}).encode()
        yield httpx.Response(
            401,
            headers={"content-type": "application/json"},
            stream=httpx.ByteStream(payload),
        )

    monkeypatch.setattr(api_client, "API_BASE_URL", "http://api.test")
    monkeypatch.setattr(api_client, "SERVICE_API_KEY", "test-service-key", raising=False)
    monkeypatch.setattr(api_client.httpx, "stream", fake_stream)

    with pytest.raises(api_client.ApiError) as error:
        list(api_client.stream_request("/messages/stream", body={"message": "안녕"}, token="fan-token"))

    assert error.value.status_code == 401
    assert error.value.detail == "서비스 API 키가 필요합니다."
    assert seen["headers"]["X-API-Key"] == "test-service-key"
