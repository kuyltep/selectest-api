from typing import List
from pydantic import Field, AnyHttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    database_url: str = Field(
        "postgresql+asyncpg://postgres:postgres@db:5432/postgres_typo",
    )
    log_level: str = "INFO"
    parse_schedule_minutes: int = 5
    
    api_parse_url : AnyHttpUrl = Field(..., description="Url for API parsing vacancies")
    
    cors_origins: List[str] = Field(
      default=["*"],
      description="Allowed origins for CORS"
    )


settings = Settings()
