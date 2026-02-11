from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    app_env: str = "development"
    app_secret_key: str = "CHANGE-ME-IN-PRODUCTION"

    # Microsoft Azure AD
    azure_client_id: str = ""
    azure_client_secret: str = ""
    azure_tenant_id: str = ""
    azure_redirect_uri: str = "http://localhost:8000/api/v1/auth/callback"

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/cold_email_agent"

    # CORS
    cors_origins: str = "http://localhost:5173"

    # Phase 2 placeholders
    apollo_api_key: str = ""
    anthropic_api_key: str = ""

    @property
    def azure_authority(self) -> str:
        return f"https://login.microsoftonline.com/{self.azure_tenant_id}"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
