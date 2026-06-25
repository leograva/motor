from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "motor-aprovacao"
    app_env: str = "development"
    app_debug: bool = False

    database_url: str
    database_sync_url: str

    model_path: str = "src/ml/model.pkl"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
