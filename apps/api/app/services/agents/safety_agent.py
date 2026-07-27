from app.services.agents.base import BaseAgent
from app.schemas.domain import GraphState

class SafetyAgent(BaseAgent):
    async def execute(self, state: GraphState) -> GraphState:
        # TODO: Implement safety logic for Module 05
        return state
