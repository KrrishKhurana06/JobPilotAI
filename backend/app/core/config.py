"""Backend core configuration"""

import os
import secrets
from functools import lru_cache
from typing import List, Union
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Application
    APP_NAME: str = "JobPilot AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"
    
    # Security - SECRET_KEY must be set via environment variable in production
    # In development, a random key is generated if not set
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:5173", "http://localhost:3000"]
    )

    # Database
    DATABASE_URL: str = "sqlite:///storage/jobpilot.db"

    # Storage
    UPLOAD_DIR: str = "./storage/uploads"
    GENERATED_DIR: str = "./storage/generated"

    # AI Engine
    PRIMARY_LLM_PROVIDER: str = "ollama"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_DEFAULT_MODEL: str = "llama3.2"
    EMBEDDING_PROVIDER: str = "sentence_transformers"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # Scheduler
    SCHEDULER_ENABLED: bool = True


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance with SECRET_KEY validation"""
    settings = Settings()
    
    # Validate SECRET_KEY - generate secure default for development
    if not settings.SECRET_KEY:
        if os.environ.get('APP_ENV') == 'production':
            raise RuntimeError('SECRET_KEY environment variable must be set in production')
        # Generate a secure random key for development
        import secrets
        object.__setattr__(settings, 'SECRET_KEY', secrets.token_urlsafe(32))
    
    return settings


settings = get_settings()