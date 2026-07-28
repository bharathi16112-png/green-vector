"""
Governance Services — Module 06

Exposes repository-backed governance services for the new audit endpoints:
    - DecisionHistoryService  → get_decision_history()
    - AuditService            → get_audit_history()
    - GovernanceService       → get_governance_summary()
    - RecommendationVersionService → get_recommendation_versions()

All services follow the same pattern:
    Router → Service → MissionProvider → Repository → Mapper → DTO

No service bypasses MissionProvider.
No service contains raw SQL.
"""

from .decision_history_service import get_decision_history
from .audit_service import get_audit_history
from .governance_service import get_governance_summary
from .recommendation_version_service import get_recommendation_versions

__all__ = [
    "get_decision_history",
    "get_audit_history",
    "get_governance_summary",
    "get_recommendation_versions",
]
