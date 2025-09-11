from typing import Optional

from pydantic import SecretStr

from application.configs.base_llm_settings import (
    BaseLLMGenerationSettings,
    BaseLLMProviderSettings,
)
from application.repositories.abstract_get_album_repo import AbstractGetAlbumRepository
from application.services.llm_service import AbstractLLMService
from application.services.prompt_loader import AbstractPromptLoaderService
from application.use_cases.album_lookup import AlbumLookup
from application.use_cases.naive_album_cleaner import NaiveAlbumCleaner
from application.use_cases.quality_checker import QualityChecker
from application.use_cases.rag_album_cleaner import RAGAlbumCleaner
from application.use_cases.search_terms_extractor import SearchTermsExtractor
from infrastructure.repositories.spotify_get_album_repo import SpotifyGetAlbumRepository
from infrastructure.services.openrouter_llm_service import OpenRouterLLMService
from infrastructure.services.yaml_prompt_loader import YAMLPromptLoaderService
from infrastructure.settings.settings import Settings
from infrastructure.workflow.album_cleaner import AlbumCleanerWorkflow


class AlbumCleanerWorkflowFactory:
    """
    Factory class for creating AlbumCleanerWorkflow instances with dependency injection.
    """

    def __init__(self, settings: Optional[Settings] = None):
        """
        Initialize the factory with settings.

        Args:
            settings: Application settings containing API keys and configuration
        """
        self.settings = settings

    def create_workflow(self, llm_provider: str = "openrouter") -> AlbumCleanerWorkflow:
        """
        Create and return the AlbumCleanerWorkflow with all dependencies injected.

        Args:
            llm_provider: The LLM provider to use ('openrouter' for now)

        Returns:
            Configured AlbumCleanerWorkflow instance
        """
        # LLM Provider Settings (using OpenRouter as default)
        if llm_provider == "openrouter":
            api_key = self.settings.openrouter_api_key if self.settings and self.settings.openrouter_api_key else "your_openrouter_api_key"
            llm_provider_config = BaseLLMProviderSettings(
                provider="openrouter",
                model_name="microsoft/wizardlm-2-8x22b",  # Example model, adjust as needed
                api_key=api_key,
                api_base_url="https://openrouter.ai/api/v1",
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {llm_provider}")

        # Generation Settings
        generation_config = BaseLLMGenerationSettings(
            temperature=0.1,
            max_output_tokens=2000,
            top_p=0.9,
            max_workers=1,
        )

        # Services
        llm_service: AbstractLLMService = OpenRouterLLMService(llm_provider_config)
        prompt_loader: AbstractPromptLoaderService = YAMLPromptLoaderService()

        # Repository
        # Use Spotify credentials from settings
        if self.settings and self.settings.spotify_client_id and self.settings.spotify_client_secret:
            album_repo: AbstractGetAlbumRepository = SpotifyGetAlbumRepository(
                client_id=self.settings.spotify_client_id,
                client_secret=self.settings.spotify_client_secret,
            )
        else:
            raise ValueError("Spotify credentials not found in settings. Please set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET environment variables.")

        # Use Cases
        search_terms_extractor = SearchTermsExtractor(
            llm_service=llm_service,
            prompt_loader=prompt_loader,
            generation_config=generation_config,
        )

        album_lookup = AlbumLookup(get_album_repo=album_repo)

        rag_cleaner = RAGAlbumCleaner(
            llm_service=llm_service,
            prompt_loader=prompt_loader,
            generation_config=generation_config,
        )

        naive_cleaner = NaiveAlbumCleaner(
            llm_service=llm_service,
            prompt_loader=prompt_loader,
            generation_config=generation_config,
        )

        quality_checker = QualityChecker(
            llm_service=llm_service,
            prompt_loader=prompt_loader,
            generation_config=generation_config,
        )

        # Workflow
        workflow = AlbumCleanerWorkflow(
            search_terms_extractor=search_terms_extractor,
            album_lookup=album_lookup,
            rag_cleaner=rag_cleaner,
            naive_cleaner=naive_cleaner,
            quality_checker=quality_checker,
        )

        return workflow


# Backward compatibility function
def create_album_cleaner_workflow(llm_provider: str = "openrouter", settings: Optional[Settings] = None) -> AlbumCleanerWorkflow:
    """
    Create and return the AlbumCleanerWorkflow with all dependencies injected.
    This function is kept for backward compatibility.

    Args:
        llm_provider: The LLM provider to use ('openrouter' for now)
        settings: Application settings

    Returns:
        Configured AlbumCleanerWorkflow instance
    """
    factory = AlbumCleanerWorkflowFactory(settings)
    return factory.create_workflow(llm_provider)