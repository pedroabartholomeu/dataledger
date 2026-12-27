from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DataLedger"
    app_env: str = "development"
    demo_mode: bool = True
    database_url: str = "sqlite:///./dpo_ops_demo.db"
    workspaces_dir: str = "data/workspaces"
    telemetry_enabled: bool = False
    log_level: str = "INFO"

    auth_enabled: bool = True
    auth_session_timeout_minutes: int = 30

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
