from pydantic_settings import BaseSettings


class BaseLLMProviderSettings(BaseSettings):
    """
    Base settings for LLM provider configuration.
    """
    provider: str
    model_name: str
    api_key: str
    api_base_url: str

class BaseLLMGenerationSettings(BaseSettings):
    """
    Settings for LLM extraction use cases, extending base generation settings.
    This can be further customized for specific extraction configurations.
    """

    temperature: float
    max_output_tokens: int
    top_p: float
    max_workers: int
