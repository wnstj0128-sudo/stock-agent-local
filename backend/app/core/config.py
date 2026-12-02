from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    app_env: str = "local"
    app_name: str = "Stock Agent Lab"
    database_url: str = f"sqlite:///{(PROJECT_DIR / 'data' / 'stock_agent.db').as_posix()}"
    parquet_data_dir: str = str(PROJECT_DIR / "data")
    market_data_provider: str = "mock"
    tossinvest_client_id: str = ""
    tossinvest_client_secret: str = ""
    tossinvest_account: str = ""
    toss_api_base_url: str = ""
    api_host: str = "127.0.0.1"
    api_port: int = 8100
    enable_live_trading: bool = False
    enable_paper_trading: bool = True
    cors_origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]
    model_config = SettingsConfigDict(env_file=(PROJECT_DIR / ".env", BACKEND_DIR / ".env"), extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()

