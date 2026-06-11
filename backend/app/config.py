from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/chemchat"
    jwt_secret_key: str = "chemchat-dev-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    default_username: str = "demo"
    default_password: str = "demo123456"
    default_model_name: str = "qwen3.6-plus"
    dashscope_api_key: str = ""
    dashscope_base_url: str = "https://dashscope.aliyuncs.com/api/v1"
    upload_dir: str = "uploads"
    benchmark_dir: str = str(REPO_ROOT / "benchmark")
    frontend_origin: str = "http://localhost:3000"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir).resolve()

    @property
    def benchmark_path(self) -> Path:
        return Path(self.benchmark_dir).resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()
