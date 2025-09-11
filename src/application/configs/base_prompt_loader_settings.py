from pydantic_settings import BaseSettings


class BasePromptLoaderSettings(BaseSettings):
    """Settings for loading generation prompts from YAML files."""

    file_path: str
