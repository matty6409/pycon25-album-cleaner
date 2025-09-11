from abc import ABC, abstractmethod
from typing import List, Type

from pydantic import BaseModel

from application.configs.base_llm_settings import (
    BaseLLMGenerationSettings,
    BaseLLMProviderSettings,
)
from domain.dtos.structured_ai_message import StructuredAIMessage
from domain.value_objects.prompt import Prompt


class AbstractLLMService(ABC):
    """
    Abstract LLM service that separates provider config (init-time)
    from generation config (runtime).

    The provider config is set once during initialization and contains
    things like model name, credentials, endpoints that don't change.

    The generation config is passed per request and contains runtime
    parameters like temperature, max_tokens that can vary by use case.
    """

    def __init__(self, provider_config: BaseLLMProviderSettings):
        """
        Initialize the LLM service with provider configuration settings.
        Args:
            provider_config (BaseLLMProviderSettings): Configuration settings for the LLM provider.
        """
        self.provider_config = provider_config

    @abstractmethod
    def generate(
        self,
        prompt: Prompt,
        generation_config: BaseLLMGenerationSettings,
        response_schema: Type[BaseModel],
    ) -> StructuredAIMessage:
        """
        Generate a response using runtime generation configuration.

        Args:
            prompt: The prompt to send to the LLM
            generation_config: Runtime parameters (temperature, max_tokens, etc.)
            response_schema: Optional Pydantic model to parse the response; free text return if None

        Returns:
            Structured AI response with parsed PolicyContent and metadata
        """
        pass

    @abstractmethod
    def generate_in_batch(
        self,
        prompts: List[Prompt],
        generation_config: BaseLLMGenerationSettings,
        response_schema: Type[BaseModel],
    ) -> List[StructuredAIMessage]:
        """
        Run generate() in parallel for a batch of prompts.

        Args:
            prompts: List of prompts to process
            generation_config: LLM generation config
            response_schema: Pydantic model for response parsing

        Returns:
            List of StructuredAIMessage, in the same order as prompts
        """
        pass