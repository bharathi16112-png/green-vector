from abc import ABC, abstractmethod
from typing import Type
from pydantic import BaseModel
from ..models import LLMConfiguration, GenerationResult

class LLMProvider(ABC):
    """Abstract interface for LLM providers."""
    
    def __init__(self, config: LLMConfiguration):
        self.config = config

    @abstractmethod
    async def generate_async(self, prompt: str, prompt_version: str, response_schema: Type[BaseModel]) -> GenerationResult:
        """
        Generates a structured response from the LLM.
        
        Args:
            prompt: The full prompt (system + user).
            prompt_version: The version string for metadata tracking.
            response_schema: The Pydantic model to constrain and parse the output.
            
        Returns:
            GenerationResult containing the parsed response and LLMMetadata.
        """
        pass
