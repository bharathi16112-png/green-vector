from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class RetrievalEvidence:
    source: str
    content: str


class KnowledgeRetrievalService:
    """Simple grounding layer that returns evidence snippets for Module 08."""

    def __init__(self) -> None:
        self.documents = {
            "operational_manuals": "Dispatch guidance recommends validating weather and safety constraints before execution.",
            "dispatcher_sops": "Dispatcher SOPs require reviewer confirmation before rerouting a mission.",
            "weather_procedures": "Weather procedures require cross-checking temperature, turbulence, and contrail risk.",
            "fuel_policies": "Fuel policies favor altitude changes that reduce burn without violating safety limits.",
            "safety_regulations": "Safety regulations require maintained separation and hazard mitigation.",
        }

    def retrieve(self, query: str) -> list[RetrievalEvidence]:
        query_lower = query.lower()
        results: list[RetrievalEvidence] = []
        for key, value in self.documents.items():
            if query_lower in key.lower() or query_lower in value.lower():
                results.append(RetrievalEvidence(source=key, content=value))
        return results or [RetrievalEvidence(source="operational_manuals", content=self.documents["operational_manuals"])]
