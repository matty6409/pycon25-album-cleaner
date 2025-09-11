from typing import Optional

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Pydantic settings for environment/configuration variables.
    Loads from .env by default.
    """

    # Spotify API settings (required)
    spotify_client_id: str = Field(alias="SPOTIFY_CLIENT_ID")
    spotify_client_secret: str = Field(alias="SPOTIFY_CLIENT_SECRET")

    # Perplexity API settings (optional)
    perplexity_api_key: Optional[str] = Field(default=None, alias="PERPLEXITY_API_KEY")
    perplexity_model: str = Field(default="sonar-pro")
    perplexity_base_url: str = Field(default="https://api.perplexity.ai")

    # DeepSeek API settings (optional)
    deepseek_api_key: Optional[str] = Field(default=None, alias="DEEPSEEK_API_KEY")
    deepseek_model: str = Field(default="deepseek-chat", alias="DEEPSEEK_MODEL")
    deepseek_base_url: str = Field(default="https://api.deepseek.ai")

    # OpenRouter API settings (optional)
    openrouter_api_key: Optional[str] = Field(default=None, alias="OPENROUTER_API_KEY")
    openrouter_model: str = Field(
        default="openai/gpt-oss-120b:free", alias="OPENROUTER_MODEL"
    )
    openrouter_base_url: str = Field(default="https://openrouter.ai/api/v1/chat/completions")

    @model_validator(mode="after")
    def validate_required_credentials(self):
        missing = []
        if not self.spotify_client_id:
            missing.append("SPOTIFY_CLIENT_ID")
        if not self.spotify_client_secret:
            missing.append("SPOTIFY_CLIENT_SECRET")
        if not any([
            self.perplexity_api_key,
            self.deepseek_api_key,
            self.openrouter_api_key
        ]):
            missing.extend(["PERPLEXITY_API_KEY", "DEEPSEEK_API_KEY", "OPENROUTER_API_KEY"])
        
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
        return self

    class Config:
        env_file = ".env"
        extra = "ignore"  # Ignore extra fields in .env file

settings = Settings() # type: ignore