from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/jobfinder"
    secret_key: str = "dev-secret-key-change-in-production"
    admin_email: str = "admin@example.com"
    admin_password_hash: str = ""
    internal_token: str = "dev-internal-token-change-in-production"

    # Auth settings
    access_token_expire_minutes: int = 1440  # 24 hours
    refresh_token_expire_days: int = 7
    cookie_secure: bool = False  # Set True in production (HTTPS)
    login_max_attempts: int = 5
    login_lockout_minutes: int = 15

    # Environment
    environment: str = "development"


settings = Settings()
