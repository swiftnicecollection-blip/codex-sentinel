from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    github_token: str = Field(..., validation_alias="GITHUB_TOKEN")
    github_webhook_secret: str = Field(..., validation_alias="GITHUB_WEBHOOK_SECRET")
    openai_api_key: str = Field(..., validation_alias="OPENAI_API_KEY")
    port: int = Field(8000, validation_alias="PORT")
    log_level: str = Field("info", validation_alias="LOG_LEVEL")

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )


settings = Settings()