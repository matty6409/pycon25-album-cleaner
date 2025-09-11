from typing import cast, List

from pydantic import BaseModel, RootModel

from application.configs.base_llm_settings import BaseLLMGenerationSettings
from application.configs.base_prompt_loader_settings import BasePromptLoaderSettings
from application.services.llm_service import AbstractLLMService
from application.services.prompt_loader import AbstractPromptLoaderService
from domain.states.album_cleaner_state import AlbumCleanerState


class SearchTermsResponse(RootModel[List[str]]):
    root: List[str]


class SearchTermsExtractor:
    """
    This usecase governs the logic of extracting search terms from given albums
    """

    def __init__(
        self,
        llm_service: AbstractLLMService,
        prompt_loader: AbstractPromptLoaderService,
        generation_config: BaseLLMGenerationSettings,
    ):
        self.llm_service = llm_service
        self.prompt_loader = prompt_loader
        self.generation_config = generation_config

    def extract_search_terms(self, state: AlbumCleanerState) -> AlbumCleanerState:
        # Load the prompt
        config = BasePromptLoaderSettings(file_path="prompts/search_terms_prompt.yaml")
        prompt = self.prompt_loader.load(state, config)

        # Generate response using LLM
        response_message = self.llm_service.generate(
            prompt=prompt,
            generation_config=self.generation_config,
            response_schema=SearchTermsResponse,
        )

        # Extract the search terms from the response
        search_terms = cast(SearchTermsResponse, response_message.response).root

        # Update the state with the extracted search terms
        state.query_terms = search_terms

        return state