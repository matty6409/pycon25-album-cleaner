from typing import cast, List

from pydantic import BaseModel

from application.configs.base_llm_settings import BaseLLMGenerationSettings
from application.configs.base_prompt_loader_settings import BasePromptLoaderSettings
from application.services.llm_service import AbstractLLMService
from application.services.prompt_loader import AbstractPromptLoaderService
from domain.states.album_cleaner_state import AlbumCleanerState


class QualityCheckResponse(BaseModel):
    approved: bool
    issues: List[str]
    recommendations: List[str]
    confidence_score: float
    language_compliance: bool
    track_number_compliance: bool
    wrong_list: bool
    mis_cleaned: bool
    llm_fallback_suggestion: str


class QualityChecker:
    """
    This usecase checks the quality of the cleaned music album files. (feedback mechanism)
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

    def check_quality(self, state: AlbumCleanerState) -> AlbumCleanerState:
        # Load the prompt
        config = BasePromptLoaderSettings(file_path="prompts/quality_assurance_prompt.yaml")
        prompt = self.prompt_loader.load(state, config)

        # Generate response using LLM
        response_message = self.llm_service.generate(
            prompt=prompt,
            generation_config=self.generation_config,
            response_schema=QualityCheckResponse,
        )

        # Extract the quality check results from the response
        quality_response = cast(QualityCheckResponse, response_message.response)

        # Update the state with the quality check results
        state.qc_mis_cleaned = quality_response.mis_cleaned
        state.qc_wrong_list = quality_response.wrong_list
        state.qc_comments = quality_response.issues + quality_response.recommendations
        state.qa_confidence = quality_response.confidence_score

        return state