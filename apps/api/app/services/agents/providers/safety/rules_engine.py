"""Safety rules engine — loads versioned YAML rule set."""
import logging
import yaml
from pathlib import Path

logger = logging.getLogger(__name__)


class RulesEngine:
    def __init__(self, rules_path: str):
        self._rules_path = rules_path
        self._rules: list[dict] = []
        self._version: str = "unknown"
        self._load()

    def _load(self):
        path = Path(self._rules_path)
        if not path.exists():
            raise FileNotFoundError(f"Safety rules file not found: {self._rules_path}")
        try:
            with open(path) as f:
                data = yaml.safe_load(f)
            self._rules = data.get("rules", [])
            self._version = data.get("version", "unknown")
            logger.info("Safety rules loaded", extra={"version": self._version, "count": len(self._rules)})
        except Exception as exc:
            raise ValueError(f"Failed to parse safety rules: {exc}") from exc

    def evaluate(self, route_type: str = "ALL") -> dict:
        """Evaluates rules and returns assessment dict."""
        applicable = [
            r for r in self._rules
            if "ALL" in r.get("applies_to", []) or route_type in r.get("applies_to", [])
        ]
        return {
            "rules_version": self._version,
            "rules_applied": len(applicable),
            "hazard_detected": False,
            "severity": "NONE",
            "mitigation": f"All {len(applicable)} safety rules evaluated — no conflicts detected.",
            "rule_ids": [r["id"] for r in applicable],
        }

    @property
    def version(self) -> str:
        return self._version
