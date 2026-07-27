from app.schemas.domain import MissionState
from .models import PromptDefinition

class ExplainabilityPromptBuilder:
    """Builds the final prompt by injecting facts into the PromptDefinition."""
    
    @staticmethod
    def build(prompt_def: PromptDefinition, state: MissionState) -> str:
        """
        Combines system and user prompts, injecting verified facts from MissionState.
        """
        # Serialize the state we want the LLM to base its reasoning on
        context = {
            "mission": state.mission.model_dump(mode="json") if state.mission else None,
            "weather": state.context.weather.model_dump(mode="json") if state.context.weather else None,
            "contrail": state.context.contrail.model_dump(mode="json") if state.context.contrail else None,
            "fuel": state.context.fuel.model_dump(mode="json") if state.context.fuel else None,
            "safety": state.context.safety.model_dump(mode="json") if state.context.safety else None,
        }
        
        # We use a simple replacement, or can use json.dumps for the context block
        import json
        context_str = json.dumps(context, indent=2)
        
        # Inject into the user prompt where {FACTS} is expected
        injected_user = prompt_def.user_prompt.replace("{FACTS}", context_str)
        
        return f"{prompt_def.system_prompt}\n\n{injected_user}"
