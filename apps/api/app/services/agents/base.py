from abc import ABC, abstractmethod
from enum import Enum
from app.schemas.domain import MissionState

class ErrorStrategy(str, Enum):
    RETRY = "RETRY"
    PARTIAL_COMPLETION = "PARTIAL_COMPLETION"
    GRACEFUL_DEGRADATION = "GRACEFUL_DEGRADATION"
    STOP_WORKFLOW = "STOP_WORKFLOW"

class BaseAgent(ABC):
    name: str
    version: str = "1.0.0"
    description: str = "Base agent"
    error_strategy: ErrorStrategy = ErrorStrategy.STOP_WORKFLOW
    
    @property
    def input_type(self) -> type:
        return MissionState
        
    @property
    def output_type(self) -> type:
        return MissionState

    @abstractmethod
    async def execute(self, state: MissionState) -> MissionState:
        pass
