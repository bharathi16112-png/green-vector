from .weather_agent import WeatherAgent
from .contrail_agent import ContrailAgent
from .fuel_agent import FuelAgent
from .safety_agent import SafetyAgent
from .explainability_agent import ExplainabilityAgent

class AgentRegistry:
    @staticmethod
    def get_mission_pipeline():
        """
        Returns the standard sequence of agents to execute for a mission.
        Adding new agents (Cost Agent, SAF Agent) is localized here.
        """
        return [
            WeatherAgent(),
            ContrailAgent(),
            FuelAgent(),
            SafetyAgent(),
            ExplainabilityAgent()
        ]
