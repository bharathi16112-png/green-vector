from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class MissionMemoryEntry:
    mission_id: str
    summary: str
    tags: list[str] = field(default_factory=list)


class MissionMemoryService:
    """Lightweight in-memory memory layer for Module 08."""

    def __init__(self) -> None:
        self.short_term_memory: dict[str, list[dict[str, Any]]] = {}
        self.mission_memory: dict[str, list[MissionMemoryEntry]] = {}
        self.cross_mission_learnings: list[dict[str, Any]] = []

    def remember(self, mission_id: str, payload: dict[str, Any]) -> None:
        self.short_term_memory.setdefault(mission_id, []).append(payload)
        self.mission_memory.setdefault(mission_id, []).append(
            MissionMemoryEntry(mission_id=mission_id, summary=str(payload.get("recommendation", "")), tags=payload.get("tags", []))
        )

    def get_short_term_memory(self, mission_id: str) -> list[dict[str, Any]]:
        return list(self.short_term_memory.get(mission_id, []))

    def get_mission_memory(self, mission_id: str) -> list[MissionMemoryEntry]:
        return list(self.mission_memory.get(mission_id, []))

    def record_learning(self, mission_id: str, lesson: str, tags: list[str] | None = None) -> None:
        self.cross_mission_learnings.append({"mission_id": mission_id, "lesson": lesson, "tags": tags or []})

    def search_similar_missions(self, mission_id: str, limit: int = 3) -> list[dict[str, Any]]:
        matches = []
        for entry in self.cross_mission_learnings:
            if entry["mission_id"] != mission_id:
                matches.append(entry)
        return matches[:limit]
