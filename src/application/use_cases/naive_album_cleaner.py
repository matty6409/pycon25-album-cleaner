from typing import cast, Dict

from pydantic import BaseModel

from application.configs.base_llm_settings import BaseLLMGenerationSettings
from application.configs.base_prompt_loader_settings import BasePromptLoaderSettings
from application.services.llm_service import AbstractLLMService
from application.services.prompt_loader import AbstractPromptLoaderService
from domain.states.album_cleaner_state import AlbumCleanerState


class CleanerResponse(BaseModel):
    mapping: Dict[str, str]


class NaiveAlbumCleaner:
    """
    This usecase cleans up local music album files without official track data (naive cleaning).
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

    def clean_files(self, state: AlbumCleanerState) -> AlbumCleanerState:
        # Load the prompt
        config = BasePromptLoaderSettings(file_path="prompts/naive_cleaner_prompt.yaml")
        prompt = self.prompt_loader.load(state, config)

        # Generate response using LLM
        response_message = self.llm_service.generate(
            prompt=prompt,
            generation_config=self.generation_config,
            response_schema=CleanerResponse,
        )

        # Extract the mapping from the response
        cleaner_response = cast(CleanerResponse, response_message.response)
        mapping = cleaner_response.mapping

        # Update cleaned_tracks with the cleaned titles
        for old_file, new_file in mapping.items():
            # Find the track with matching file name
            for track_num, track in state.original_tracks.items():
                if track.file.full_name == old_file:
                    # Extract title from new_file (format: "XX Title.ext")
                    parts = new_file.split(' ', 1)
                    if len(parts) == 2:
                        track_number_str, title_with_ext = parts
                        title = title_with_ext.rsplit('.', 1)[0]  # Remove extension
                        # Update cleaned_tracks
                        if track_num in state.cleaned_tracks:
                            state.cleaned_tracks[track_num].title = title
                    break

        return state