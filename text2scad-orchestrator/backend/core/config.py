"""
Configuration management for the Text2SCAD Orchestrator.
Centralizes environment variables and application settings.
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    # OpenAI Configuration
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4-turbo-preview"

    # Application Settings
    log_level: str = "INFO"
    workspace_dir: str = "/app/workspace"
    
    # LangGraph Configuration
    max_retries: int = 3
    
    # OpenSCAD Configuration
    openscad_binary: str = "openscad"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
