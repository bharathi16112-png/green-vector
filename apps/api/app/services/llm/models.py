from typing import Any, Dict, Optional
from pydantic import BaseModel
from app.schemas.domain import LLMMetadata

class LLMConfiguration(BaseModel):
    """Configuration for LLM model execution."""
    model: str
    temperature: float = 0.0
    top_p: float = 0.95
    max_output_tokens: int = 2048
    timeout: int = 30

class PromptDefinition(BaseModel):
    """Loaded prompt with metadata."""
    version: str
    system_prompt: str
    user_prompt: str

class GenerationResult(BaseModel):
    """Result of an LLM generation call."""
    parsed_response: Any
    metadata: LLMMetadata
