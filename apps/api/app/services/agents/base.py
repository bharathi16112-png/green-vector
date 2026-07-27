from typing import Any
from app.schemas.domain import GraphState

class BaseAgent:
    async def execute(self, state: GraphState) -> GraphState:
        raise NotImplementedError('execute() must be implemented by subclasses')
