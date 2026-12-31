"""서비스 설정과 앱 데이터 파일 경로입니다."""

import os
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

SERVICE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = SERVICE_DIR / "data"
APP_DATA_DIR = Path(os.environ.get("APP_DATA_DIR", SERVICE_DIR))
DB_PATH = APP_DATA_DIR / "idol.db"
PHOTOS_DIR = APP_DATA_DIR / "photos"
IDOLS_JSON_PATH = DATA_DIR / "idols.json"
SCHEDULES_JSON_PATH = DATA_DIR / "schedules.json"
PROFILES_DIR = DATA_DIR / "profiles"

MANAGER_USERNAME = "manager"
ACCESS_TOKEN_TTL_SECONDS = 60 * 60


def _find_env_file() -> Path | None:
    """현재 폴더부터 상위 폴더를 올라가며 .env 위치만 찾습니다."""
    for parent in Path(__file__).resolve().parents:
        candidate = parent / ".env"
        if candidate.is_file():
            return candidate
    return None


def _built_deployment_time() -> str:
    """빌드 시각 파일을 읽어 컨테이너 재시작에도 같은 시각을 씁니다."""
    build_time_file = SERVICE_DIR / ".deployed_at"
    if build_time_file.is_file():
        return build_time_file.read_text(encoding="utf-8").strip()
    return "local"


class Settings(BaseSettings):
    """앱의 비밀 값과 배포 버전 설정입니다."""

    model_config = SettingsConfigDict(env_file=_find_env_file(), env_file_encoding="utf-8", extra="ignore")

    upstage_api_key: str
    service_api_key: str = Field(min_length=1)
    manager_password: str = Field(min_length=1)
    api_url: str = "http://127.0.0.1:8000"
    codex_timeout_seconds: int = 180
    git_sha: str = "local"
    deployed_at: str = Field(default_factory=_built_deployment_time)


def codex_home() -> Path:
    """Codex CLI의 이미지 출력 위치를 돌려줍니다."""
    return Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
