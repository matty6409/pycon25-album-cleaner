from abc import ABC, abstractmethod

from application.configs.base_prompt_loader_settings import BasePromptLoaderSettings
from domain.states.album_cleaner_state import AlbumCleanerState
from domain.value_objects.prompt import Prompt


class AbstractPromptLoaderService(ABC):
    """
    Abstract prompt loader service that handles loading prompts from various sources.

    The loader config is passed during execution to allow for dynamic configuration
    per load operation.
    """

    def __init__(self):
        """Initialize the prompt loader service without configuration."""
        pass

    @abstractmethod
    def load(self, state: AlbumCleanerState, config: BasePromptLoaderSettings) -> Prompt:
        """
        Load a prompt with dynamic configuration.

        Args:
            state: Current state for context and variable substitution
            config: Prompt loader configuration, loader configs could be loaded from config

        Returns:
            Prompt object containing the loaded and processed prompt content
        """
        pass