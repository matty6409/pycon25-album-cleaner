from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class TokenUsage(BaseModel):
    """Token usage statistics for an AI model response."""

    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    total_tokens: Optional[int] = None


class StructuredAIMessage(BaseModel):
    """
    Generalized structured response from an LLM provider.

    Common interface for responses from various LLM providers.
    """

    # The parsed structured data as a Pydantic model or raw content
    response: BaseModel | str

    # Token usage statistics for the LLM call
    token_usage: TokenUsage

    # Provider response metadata
    raw_response_id: str
    model_name: str
    finish_reason: str
    inference_time: datetime
    think: bool = False

    # Provider-specific metadata that doesn't fit common fields
    provider_specific_data: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        extra = "forbid"
        validate_assignment = True
