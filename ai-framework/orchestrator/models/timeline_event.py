"""Timeline event model — immutable journal entry.

LAYER: SYSTEM LAYER
RULES:
- Append-only to timeline-events.jsonl.
- Never modify or delete existing events.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
import json


@dataclass
class TimelineEvent:
    """A single immutable event in the project execution history."""
    timestamp: str          # ISO datetime
    event_type: str         # TASK_STARTED | TASK_COMPLETED | TASK_INTERRUPTED | TASK_RESUMED
                            # AHWI_CREATED | AHWI_STARTED | AHWI_COMPLETED | AHWI_CANCELLED
                            # PHASE_STARTED | PHASE_COMPLETED
                            # SNAPSHOT_CREATED | CHECKPOINT_SAVED | MIGRATION
    task_id: str            # TASK-XX-XX or AHWI-XXX or snapshot ID
    origin: str             # PLANNED | AD_HOC | SYSTEM
    details: dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps({
            "timestamp": self.timestamp,
            "event_type": self.event_type,
            "task_id": self.task_id,
            "origin": self.origin,
            "details": self.details,
        }, ensure_ascii=False)

    @classmethod
    def from_json(cls, line: str) -> "TimelineEvent":
        data = json.loads(line)
        return cls(
            timestamp=data["timestamp"],
            event_type=data["event_type"],
            task_id=data["task_id"],
            origin=data["origin"],
            details=data.get("details", {}),
        )

    @classmethod
    def create(
        cls,
        event_type: str,
        task_id: str,
        origin: str = "SYSTEM",
        details: dict[str, Any] | None = None,
    ) -> "TimelineEvent":
        """Factory for creating a new event with current timestamp."""
        return cls(
            timestamp=datetime.utcnow().isoformat() + "Z",
            event_type=event_type,
            task_id=task_id,
            origin=origin,
            details=details or {},
        )
