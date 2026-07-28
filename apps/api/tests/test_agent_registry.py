from app.services.agents.registry import AgentRegistry

def test_pipeline_order():
    pipeline = AgentRegistry.get_mission_pipeline()
    names = [agent.name for agent in pipeline]
    
    assert names == [
        "Weather Intelligence",
        "Contrail Intelligence",
        "Fuel Trade-off",
        "Safety Validation",
        "Explainability Engine"
    ]
