from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.responses.replay import ReplayMissionResponse
from app.services.timeline.timeline_service import get_mission_timeline
from .replay_mapper import map_timeline_to_replay

async def get_mission_replay(mission_id: str, db: AsyncSession) -> ReplayMissionResponse:
    """
    Returns the replay history for a completed mission.
    This strictly consumes Timeline data only and never invokes LangGraph.
    """
    timeline = await get_mission_timeline(mission_id, db)
    frames = map_timeline_to_replay(timeline)
    
    return ReplayMissionResponse(
        mission_id=timeline.mission_id,
        execution_id=timeline.execution_id,
        workflow_version=timeline.summary.workflow_version,
        total_execution_time_ms=timeline.summary.execution_time_ms,
        total_frames=len(frames),
        replay_frames=frames
    )
