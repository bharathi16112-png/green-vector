from app.services.agents.base import BaseAgent
from app.schemas.domain import GraphState

class WeatherAgent(BaseAgent):
    async def execute(self, state: GraphState) -> GraphState:
        # TODO: Implement weather logic for Module 05
        return state
