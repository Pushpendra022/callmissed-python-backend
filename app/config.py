import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator

class Settings(BaseSettings):
    callmissed_api_key: str = Field(..., validation_alias="CALLMISSED_API_KEY")
    callmissed_base_url: str = Field("https://api.callmissed.com/v1", validation_alias="CALLMISSED_BASE_URL")
    host: str = Field("0.0.0.0", validation_alias="HOST")
    port: int = Field(8000, validation_alias="PORT")
    debug: bool = Field(True, validation_alias="DEBUG")

    # Load from .env if present
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @field_validator("callmissed_api_key")
    @classmethod
    def validate_api_key(cls, v: str) -> str:
        cleaned = v.strip() if v else ""
        if not cleaned or cleaned == "cm_your_api_key_here":
            raise ValueError("CALLMISSED_API_KEY must be configured in environment or .env file.")
        if not cleaned.startswith("cm_"):
            raise ValueError("CALLMISSED_API_KEY must start with the 'cm_' prefix.")
        return cleaned

# Singleton settings loader
# We use a factory function to handle cases where settings initialization fails
# due to missing env variables on import (e.g. during testing setup)
_settings = None

def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
