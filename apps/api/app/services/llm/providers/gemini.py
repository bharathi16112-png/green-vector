import time
from typing import Type
from pydantic import BaseModel
from google import genai
from google.genai import types
from app.core.config import settings
from .base import LLMProvider
from ..models import LLMConfiguration, GenerationResult
from app.schemas.domain import LLMMetadata

# Approximate pricing for Gemini 2.0 Flash
PRICE_PER_1M_INPUT = 0.15
PRICE_PER_1M_OUTPUT = 0.60

class GeminiProvider(LLMProvider):
    """Gemini provider using google-genai structured outputs."""
    
    def __init__(self, config: LLMConfiguration):
        super().__init__(config)
        self._client = None

    @property
    def client(self) -> genai.Client:
        if self._client is None:
            self._client = genai.Client(api_key=settings.gemini_api_key)
        return self._client

    async def generate_async(self, prompt: str, prompt_version: str, response_schema: Type[BaseModel]) -> GenerationResult:
        start_time = time.time()
        
        # Configure model parameters and enforce JSON schema
        gen_config = types.GenerateContentConfig(
            temperature=self.config.temperature,
            top_p=self.config.top_p,
            max_output_tokens=self.config.max_output_tokens,
            response_mime_type="application/json",
            response_schema=response_schema
        )
        
        # Use aio if available in google-genai
        response = await self.client.aio.models.generate_content(
            model=self.config.model,
            contents=prompt,
            config=gen_config
        )
        
        latency_ms = int((time.time() - start_time) * 1000)
        
        # Parse usage metadata
        input_tokens = response.usage_metadata.prompt_token_count if response.usage_metadata else 0
        output_tokens = response.usage_metadata.candidates_token_count if response.usage_metadata else 0
        
        # Calculate cost
        cost = (input_tokens / 1_000_000 * PRICE_PER_1M_INPUT) + (output_tokens / 1_000_000 * PRICE_PER_1M_OUTPUT)
        
        metadata = LLMMetadata(
            model=self.config.model,
            prompt_version=prompt_version,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            retry_count=0,
            finish_reason=response.candidates[0].finish_reason.name if response.candidates else "UNKNOWN",
            estimated_cost_usd=round(cost, 6)
        )
        
        # Parse the JSON response directly into the expected Pydantic model
        # Because we used response_schema, the text is guaranteed to be valid JSON
        # matching the schema, but we still parse it via Pydantic for the typed object.
        parsed_obj = response_schema.model_validate_json(response.text)
        
        return GenerationResult(
            parsed_response=parsed_obj,
            metadata=metadata
        )
