from abc import ABC, abstractmethod
from app.schemas.domain import MissionState

class BaseAgent(ABC):
    name: str

    @abstractmethod
    async def execute(self, state: MissionState) -> MissionState:
        pass
