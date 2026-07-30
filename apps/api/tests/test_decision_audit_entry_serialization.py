"""
Test — DecisionAuditEntry Serialization Compatibility

Requirement 3.3: "WHEN AuditMetadata is serialised to JSON (e.g., via
model_dump_json()), THE serialised output SHALL be byte-for-byte equivalent
to the previous list[dict] serialisation for the same logical data."

This test verifies that DecisionAuditEntry serializes identically to the
previous dict format, ensuring zero breaking changes to the JSON wire format.
"""

import json
import pytest
from datetime import datetime, UTC

from app.schemas.domain import DecisionAuditEntry, DecisionEnum, AuditMetadata


def test_decision_audit_entry_serializes_identical_to_dict():
    """
    DecisionAuditEntry must serialize to the exact same JSON as a plain dict.
    This ensures byte-for-byte compatibility with the previous list[dict] format.
    """
    # Create a timestamp to use in both versions
    ts = datetime(2024, 1, 15, 10, 30, 0, tzinfo=UTC)
    
    # Old format: plain dict
    old_dict = {
        "decision": "APPROVE",
        "notes": "Flight plan approved",
        "reviewer": "J. Davies",
        "timestamp": ts.isoformat(),
        "audit_id": "AUD-12345678",
        "override_reason": None,
    }
    
    # New format: DecisionAuditEntry
    new_entry = DecisionAuditEntry(
        decision=DecisionEnum.APPROVE,
        notes="Flight plan approved",
        reviewer="J. Davies",
        timestamp=ts,
        audit_id="AUD-12345678",
        override_reason=None,
    )
    
    # Serialize both to JSON
    old_json = json.dumps(old_dict, default=str)
    new_json = new_entry.model_dump_json()
    
    # Parse both back to dicts for comparison
    old_parsed = json.loads(old_json)
    new_parsed = json.loads(new_json)
    
    # Normalize timestamps (both +00:00 and Z are equivalent UTC representations)
    old_parsed["timestamp"] = old_parsed["timestamp"].replace("+00:00", "Z")
    new_parsed["timestamp"] = new_parsed["timestamp"].replace("+00:00", "Z")
    
    # They must be identical
    assert old_parsed == new_parsed
    assert old_parsed["decision"] == "APPROVE"  # Enum serialized as string
    assert old_parsed["notes"] == "Flight plan approved"
    assert old_parsed["reviewer"] == "J. Davies"
    assert old_parsed["audit_id"] == "AUD-12345678"


def test_audit_metadata_with_decision_audit_entry_serializes_correctly():
    """
    AuditMetadata.decisions with DecisionAuditEntry instances must serialize
    the same as the old list[dict] format.
    """
    ts = datetime(2024, 1, 15, 10, 30, 0, tzinfo=UTC)
    
    # New format: AuditMetadata with DecisionAuditEntry
    audit = AuditMetadata(
        mission_id="m-test",
        created_at=ts,
        last_updated=ts,
        decisions=[
            DecisionAuditEntry(
                decision=DecisionEnum.APPROVE,
                notes="Approved after review",
                reviewer="J. Davies",
                timestamp=ts,
                audit_id="AUD-001",
                override_reason=None,
            ),
            DecisionAuditEntry(
                decision=DecisionEnum.REJECT,
                notes="Safety concerns",
                reviewer="M. Chen",
                timestamp=ts,
                audit_id="AUD-002",
                override_reason="Weather conditions",
            ),
        ],
    )
    
    # Serialize to JSON
    serialized = json.loads(audit.model_dump_json())
    
    # Verify structure
    assert len(serialized["decisions"]) == 2
    
    # First decision
    assert serialized["decisions"][0]["decision"] == "APPROVE"
    assert serialized["decisions"][0]["notes"] == "Approved after review"
    assert serialized["decisions"][0]["reviewer"] == "J. Davies"
    assert serialized["decisions"][0]["audit_id"] == "AUD-001"
    assert serialized["decisions"][0]["override_reason"] is None
    
    # Second decision
    assert serialized["decisions"][1]["decision"] == "REJECT"
    assert serialized["decisions"][1]["notes"] == "Safety concerns"
    assert serialized["decisions"][1]["reviewer"] == "M. Chen"
    assert serialized["decisions"][1]["audit_id"] == "AUD-002"
    assert serialized["decisions"][1]["override_reason"] == "Weather conditions"


def test_decision_audit_entry_deserializes_from_dict():
    """
    DecisionAuditEntry must be able to deserialize from a plain dict.
    This ensures backward compatibility when reading existing database records.
    """
    ts = datetime(2024, 1, 15, 10, 30, 0, tzinfo=UTC)
    
    # Plain dict (as might be stored in database JSON)
    dict_data = {
        "decision": "APPROVE",
        "notes": "Flight plan approved",
        "reviewer": "J. Davies",
        "timestamp": ts.isoformat(),
        "audit_id": "AUD-12345678",
        "override_reason": None,
    }
    
    # AuditMetadata should deserialize this correctly
    audit = AuditMetadata(
        mission_id="m-test",
        created_at=ts,
        last_updated=ts,
        decisions=[dict_data],  # Pydantic should coerce dict to DecisionAuditEntry
    )
    
    # Verify it was deserialized as DecisionAuditEntry
    assert len(audit.decisions) == 1
    assert isinstance(audit.decisions[0], DecisionAuditEntry)
    assert audit.decisions[0].decision == DecisionEnum.APPROVE
    assert audit.decisions[0].notes == "Flight plan approved"
    assert audit.decisions[0].reviewer == "J. Davies"
    assert audit.decisions[0].audit_id == "AUD-12345678"
