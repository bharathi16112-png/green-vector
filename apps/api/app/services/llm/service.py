import time
import logging
from typing import Type
from pydantic import BaseModel

from app.core.config import settings
from .models import LLMConfiguration, GenerationResult
from .providers.gemini import GeminiProvider

logger = logging.getLogger(__name__)

class CircuitBreakerError(Exception):
    """Raised when the LLM service circuit breaker is open."""
    pass

class LLMService:
    """
    Application-facing LLM Service.
    Wraps providers with a Circuit Breaker pattern.
    """
    
    # Circuit breaker state
    _failure_count = 0
    _last_failure_time = 0.0
    
    # Settings for circuit breaker
    MAX_FAILURES = 3
    RESET_TIMEOUT_SECONDS = 300  # 5 minutes
    
    def __init__(self):
        # Initialize default config from settings
        config = LLMConfiguration(
            model=settings.gemini_model,
            temperature=settings.gemini_temperature,
            top_p=settings.gemini_top_p,
            max_output_tokens=settings.gemini_max_tokens,
            timeout=settings.gemini_timeout
        )
        self.provider = GeminiProvider(config)
        
    @classmethod
    def _is_circuit_open(cls) -> bool:
        """Check if circuit breaker is currently open."""
        if cls._failure_count >= cls.MAX_FAILURES:
            # Check if timeout has expired
            if time.time() - cls._last_failure_time > cls.RESET_TIMEOUT_SECONDS:
                cls._failure_count = 0
                return False
            return True
        return False
        
    @classmethod
    def _record_failure(cls):
        """Record a failure and potentially trip the breaker."""
        cls._failure_count += 1
        cls._last_failure_time = time.time()
        if cls._failure_count >= cls.MAX_FAILURES:
            logger.warning(f"LLM Circuit Breaker tripped after {cls.MAX_FAILURES} failures.")
            
    async def generate_async(self, prompt: str, prompt_version: str, response_schema: Type[BaseModel]) -> GenerationResult:
        """
        Execute LLM generation with circuit breaking and retries asynchronously.
        """
        if self._is_circuit_open():
            logger.warning("LLM Circuit Breaker is OPEN. Failing fast.")
            raise CircuitBreakerError("LLM Circuit Breaker is open.")
            
        try:
            # We pass the schema directly to the provider for Structured Output
            result = await self.provider.generate_async(prompt, prompt_version, response_schema)
            # Reset failure count on success
            self.__class__._failure_count = 0
            return result
        except Exception as e:
            self._record_failure()
            logger.error(f"LLM Generation failed: {str(e)}")
            raise
