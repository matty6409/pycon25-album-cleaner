import json
from datetime import datetime
from typing import List, Optional, Type

from langchain_openai import ChatOpenAI
from pydantic import BaseModel, SecretStr

from application.configs.base_llm_settings import (
    BaseLLMGenerationSettings,
    BaseLLMProviderSettings,
)
from application.services.llm_service import AbstractLLMService
from domain.dtos.structured_ai_message import StructuredAIMessage, TokenUsage
from domain.value_objects.prompt import Prompt


class OpenRouterLLMService(AbstractLLMService):
    """
    Concrete LLM service implementation using OpenRouter via LangChain's ChatOpenAI.
    """

    def __init__(self, provider_config: BaseLLMProviderSettings):
        super().__init__(provider_config)
        self.llm = ChatOpenAI(
            api_key=SecretStr(provider_config.api_key),
            base_url=provider_config.api_base_url,
            model=provider_config.model_name,
        )

    def generate(
        self,
        prompt: Prompt,
        generation_config: BaseLLMGenerationSettings,
        response_schema: Optional[Type[BaseModel]] = None,
    ) -> StructuredAIMessage:
        # Set generation config
        self.llm.temperature = generation_config.temperature
        self.llm.max_tokens = generation_config.max_output_tokens
        self.llm.top_p = generation_config.top_p

        # Invoke LLM
        response = self.llm.invoke(prompt.content)

        # Parse response
        response_content = str(response.content)
        if response_schema:
            try:
                data = json.loads(response_content)
                parsed_response = response_schema(**data)
            except json.JSONDecodeError as e:
                print(f"❌ Failed to parse LLM response as JSON: {e}")
                print(f"Response content: {response_content[:500]}...")
                print(f"Response type: {type(response_content)}")
                # Try to extract JSON from response if it's wrapped in text
                import re

                # Look for JSON in markdown code blocks first
                json_match = re.search(r'```(?:json)?\s*([\[\{].*?[\]\}])\s*```', response_content, re.DOTALL)
                if json_match:
                    print(f"Found markdown code block match")
                    json_str = json_match.group(1).strip()
                else:
                    # Fallback: look for the first JSON-like structure in the response
                    json_match = re.search(r'([\[\{].*?[\]\}])', response_content, re.DOTALL)
                    if json_match:
                        print(f"Found fallback JSON match")
                        json_str = json_match.group(1).strip()
                    else:
                        json_str = None
                
                if json_str:
                    data = None
                    try:
                        data = json.loads(json_str)
                        # Try RootModel style first (for SearchTermsResponse), then BaseModel
                        try:
                            parsed_response = response_schema(root=data)
                            print("✅ Successfully parsed as RootModel")
                        except TypeError:
                            parsed_response = response_schema(**data)
                            print("✅ Successfully parsed as BaseModel")
                    except json.JSONDecodeError as inner_e:
                        print(f"❌ Extracted content is not valid JSON: {inner_e}")
                        print(f"Extracted content: {json_str[:200]}...")
                        raise ValueError(f"LLM response contains invalid JSON: {json_str[:200]}...")
                    except Exception as model_e:
                        print(f"❌ Failed to instantiate model: {model_e}")
                        print(f"Data type: {type(data) if data is not None else 'None'}")
                        print(f"Data: {data}")
                        raise ValueError(f"Failed to create model instance: {model_e}")
                else:
                    print(f"❌ No JSON found in response. Full response: {response_content[:500]}...")
                    raise ValueError(f"LLM response does not contain JSON: {response_content[:200]}...")
        else:
            parsed_response = response_content

        # Extract token usage
        usage = getattr(response, 'usage_metadata', None)
        token_usage = TokenUsage(
            input_tokens=usage.get("input_tokens") if usage else None,
            output_tokens=usage.get("output_tokens") if usage else None,
            total_tokens=usage.get("total_tokens") if usage else None,
        )

        # Create StructuredAIMessage
        structured_message = StructuredAIMessage(
            response=parsed_response,
            token_usage=token_usage,
            raw_response_id=str(getattr(response, 'id', '')),
            model_name=self.provider_config.model_name,
            finish_reason=getattr(response, 'response_metadata', {}).get("finish_reason", ""),
            inference_time=datetime.now(),
            think=False,
        )

        return structured_message

    def generate_in_batch(
        self,
        prompts: List[Prompt],
        generation_config: BaseLLMGenerationSettings,
        response_schema: Optional[Type[BaseModel]] = None,
    ) -> List[StructuredAIMessage]:
        # For simplicity, use loop
        return [self.generate(p, generation_config, response_schema) for p in prompts]
