"""Application configuration using pydantic-settings."""
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # App settings
    app_name: str = Field(default="AgentFlow")
    app_env: str = Field(default="development")
    secret_key: str = Field(min_length=32)
    algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=30)
    refresh_token_expire_days: int = Field(default=7)
    
    # Database settings
    database_url: str = Field(
        default="postgresql+asyncpg://agentflow:password@localhost:5432/agentflow"
    )
    sync_database_url: str = Field(
        default="postgresql://agentflow:password@localhost:5432/agentflow"
    )
    
    # Redis settings
    redis_url: str = Field(default="redis://localhost:6379/0")
    
    # CORS settings
    allowed_origins: str = Field(default="http://localhost:3000")
    
    @property
    def allowed_origins_list(self) -> List[str]:
        """Parse allowed origins string into list."""
        return [origin.strip() for origin in self.allowed_origins.split(",")]


settings = Settings()
