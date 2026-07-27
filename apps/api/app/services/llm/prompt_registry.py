import json
import logging
from pathlib import Path
from functools import lru_cache
from .models import PromptDefinition

logger = logging.getLogger(__name__)

class PromptRegistry:
    """Registry to load and cache prompt templates from disk."""
    
    BASE_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"

    @classmethod
    @lru_cache(maxsize=32)
    def get(cls, prompt_name: str) -> PromptDefinition:
        """
        Loads a prompt by name from the app/prompts directory.
        Cached so files are only read once.
        Raises FileNotFoundError if prompt does not exist.
        """
        prompt_dir = cls.BASE_DIR / prompt_name
        
        if not prompt_dir.exists():
            raise FileNotFoundError(f"Prompt directory not found: {prompt_dir}")
            
        metadata_path = prompt_dir / "metadata.json"
        system_path = prompt_dir / "system.md"
        user_path = prompt_dir / "user.md"
        
        # We fail fast if files are missing. The circuit breaker catches this in production.
        try:
            with open(metadata_path, "r", encoding="utf-8") as f:
                metadata = json.load(f)
            with open(system_path, "r", encoding="utf-8") as f:
                system_prompt = f.read()
            with open(user_path, "r", encoding="utf-8") as f:
                user_prompt = f.read()
                
            return PromptDefinition(
                version=metadata.get("version", "unknown"),
                system_prompt=system_prompt,
                user_prompt=user_prompt
            )
        except Exception as e:
            logger.error(f"Failed to load prompt '{prompt_name}': {e}")
            raise
