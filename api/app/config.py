from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    env: str = "development"
    database_url: str = "postgresql+asyncpg://finspace:finspace@localhost:5432/finspace"
    redis_url: str = "redis://localhost:6379/0"
    anthropic_api_key: str | None = None
    jwt_secret: str | None = None


settings = Settings()
