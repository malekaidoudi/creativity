"""Workflow configuration — SINGLE source of truth for step metadata.

RULES:
- UI must NEVER hardcode prompt IDs or human names.
- All prompt-to-human mapping lives here.
- Roles are abstract (Architect Agent, Developer Agent), not concrete AI products.
- Current model resolution happens at runtime, not in config.

LAYER:
- INTERFACE LAYER module.
- UI imports NOTHING from this file directly.
- All access goes through OrchestratorInterface methods.
"""
from dataclasses import dataclass
from enum import Enum


class WorkflowState(Enum):
    """Canonical workflow step states for UI consumption."""
    COMPLETED = "completed"
    CURRENT = "current"
    WAITING = "waiting"
    BLOCKED = "blocked"
    FAILED = "failed"
    SKIPPED = "skipped"
    FUTURE = "future"


@dataclass(frozen=True)
class WorkflowStepConfig:
    """Single step in the AI workflow."""
    id: str           # Internal prompt ID (e.g. "PROMPT-000")
    name: str         # Human-readable name (e.g. "PRD Analysis")
    role: str         # Abstract role (e.g. "Architect Agent")
    description: str  # Short description for UI display


# ── MODEL RESOLUTION (replaceable implementations) ──
_CURRENT_MODELS = {
    "Architect Agent": "Claude",
    "Developer Agent": "Antigravity",
}


def get_current_model(role: str) -> str:
    """Resolve abstract role to current concrete AI model."""
    return _CURRENT_MODELS.get(role, role)


# ── MAIN SEQUENCE (linear project lifecycle) ──
MAIN_SEQUENCE: list[WorkflowStepConfig] = [
    WorkflowStepConfig("PROMPT-000", "PRD Analysis",        "Architect Agent",  "Analyze PRD and create governance"),
    WorkflowStepConfig("PROMPT-001", "Implementation Plan", "Developer Agent",  "Create detailed implementation plan"),
    WorkflowStepConfig("PROMPT-002", "Plan Review",         "Architect Agent",  "Review implementation plan"),
    WorkflowStepConfig("PROMPT-003", "Development",         "Developer Agent",  "Implement the task"),
    WorkflowStepConfig("PROMPT-004", "Code Review",         "Architect Agent",  "Review code quality and compliance"),
    WorkflowStepConfig("PROMPT-005", "Validation",          "Developer Agent",  "Validate and finalize"),
]

# ── CHANGE REQUEST SEQUENCE ──
CHANGE_REQUEST_SEQUENCE: list[WorkflowStepConfig] = [
    WorkflowStepConfig("PROMPT-100", "Change Request Analysis", "Architect Agent",  "Analyze change request impact"),
    WorkflowStepConfig("PROMPT-101", "Change Execution",      "Developer Agent",  "Execute approved changes"),
]

# ── INDEX for fast lookup ──
_ALL_STEPS: dict[str, WorkflowStepConfig] = {}
_STEP_INDEX: dict[str, int] = {}


def _build_index():
    global _ALL_STEPS, _STEP_INDEX
    _ALL_STEPS = {}
    _STEP_INDEX = {}
    for i, step in enumerate(MAIN_SEQUENCE):
        _ALL_STEPS[step.id] = step
        _STEP_INDEX[step.id] = i


_build_index()


# ── Public API ──

def get_step_config(prompt_id: str) -> WorkflowStepConfig | None:
    """Return config for a given prompt ID, or None."""
    return _ALL_STEPS.get(prompt_id)


def get_step_status(step_id: str, current_step_id: str) -> WorkflowState:
    """Return WorkflowState for a step relative to the current step."""
    if step_id == current_step_id:
        return WorkflowState.CURRENT
    step_idx = _STEP_INDEX.get(step_id, -1)
    curr_idx = _STEP_INDEX.get(current_step_id, -1)
    if step_idx >= 0 and curr_idx >= 0:
        return WorkflowState.COMPLETED if step_idx < curr_idx else WorkflowState.FUTURE
    return WorkflowState.FUTURE


def get_active_sequence(prompt_id: str) -> list[WorkflowStepConfig]:
    """Return the correct sequence for the current workflow context."""
    if prompt_id in _STEP_INDEX:
        return list(MAIN_SEQUENCE)
    # Check change request sequence
    for step in CHANGE_REQUEST_SEQUENCE:
        if step.id == prompt_id:
            return list(CHANGE_REQUEST_SEQUENCE)
    # Default to main sequence
    return list(MAIN_SEQUENCE)


def get_completion_percentage(current_step_id: str) -> int:
    """Return rough completion percentage (0-100) based on main sequence position."""
    if not current_step_id:
        return 0
    total = len(MAIN_SEQUENCE)
    idx = _STEP_INDEX.get(current_step_id, -1)
    if idx < 0:
        return 0
    # Current step is "in progress", so count previous as done
    return int((idx / total) * 100)
