import os
from typing import Sequence

import yaml
from langchain_core.prompts import ChatPromptTemplate

from application.configs.base_prompt_loader_settings import BasePromptLoaderSettings
from application.services.prompt_loader import AbstractPromptLoaderService
from domain.states.album_cleaner_state import AlbumCleanerState
from domain.value_objects.prompt import Prompt


class YAMLPromptLoaderService(AbstractPromptLoaderService):
    """
    Concrete prompt loader service that loads prompts from YAML files and substitutes variables.
    """

    def _extract_input_variables(self, input_variables: Sequence[str], state: AlbumCleanerState) -> dict:
        return {var: getattr(state, var, None) for var in input_variables}

    def _format_prompt_content(self, formatted_prompt):
        # Join the messages
        return "\n".join([msg.content for msg in formatted_prompt])

    def load(self, state: AlbumCleanerState, config: BasePromptLoaderSettings) -> Prompt:
        # Load YAML file
        file_path = config.file_path
        if not os.path.isabs(file_path):
            # Get the directory of this file and construct absolute path
            current_dir = os.path.dirname(os.path.abspath(__file__))
            # Go up to src directory
            src_dir = os.path.dirname(current_dir)  # from services to infrastructure
            src_dir = os.path.dirname(src_dir)     # from infrastructure to src
            file_path = os.path.join(src_dir, file_path)

        with open(file_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        # Extract system and user
        if 'system' in data:
            system = data['system']
            user = data['user']
        elif 'quality_review' in data:
            system = data['quality_review']['system']
            user = data['quality_review']['user']
        else:
            raise ValueError("Prompt structure not recognized")

        # Create ChatPromptTemplate
        template = ChatPromptTemplate.from_messages(
            [("system", system), ("user", user)],
            template_format="jinja2",
        )

        # Extract variables
        variables = self._extract_input_variables(template.input_variables, state)

        # Format
        formatted_prompt = template.format_messages(**variables)
        content = self._format_prompt_content(formatted_prompt)

        return Prompt(content=content)
