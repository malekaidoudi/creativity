"""Phase and Task domain models.

LAYER: SYSTEM LAYER (orchestrator/models/)
RULES:
- Used by both Core and Interface layers.
- Represents immutable baseline from phases.md.
"""
from dataclasses import dataclass, field


@dataclass
class PhaseTaskDTO_v1:
    """A single task within a development phase."""
    id: str = ""
    name: str = ""
    priority: str = ""
    complexity: str = ""
    duration: str = ""
    scope: str = ""
    status: str = "PENDING"
    # v3.2.3 enriched fields
    business_value: str = ""
    acceptance_criteria: list[str] = field(default_factory=list)
    expected_result: str = ""
    tags: list[str] = field(default_factory=list)


@dataclass
class PhaseDTO_v1:
    """A development phase with its tasks."""
    id: str = ""           # e.g. "PHASE-01"
    name: str = ""         # e.g. "Foundation & Infrastructure"
    objective: str = ""
    duration: str = ""
    status: str = "PENDING"
    tasks: list[PhaseTaskDTO_v1] = field(default_factory=list)
