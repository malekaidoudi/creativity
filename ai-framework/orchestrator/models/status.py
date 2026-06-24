"""Status data model — SINGLE source of truth for workflow state."""
from dataclasses import dataclass, field
from typing import Any


class ValidationState:
    """Strict validation state machine values."""
    PENDING = "PENDING"
    SUBMITTED = "SUBMITTED"
    REVIEW_APPROVED = "REVIEW_APPROVED"
    VALIDATED = "VALIDATED"
    COMPLETE = "COMPLETE"


@dataclass
class Status:
    """Lightweight checkpoint — answers: "Where must execution resume right now?"

    RULES:
    - validation_state MUST be one of ValidationState constants
    - advance is ONLY allowed if state is REVIEW_APPROVED or VALIDATED
    - current_context replaces task/previous_task for resumption logic
    """

    phase: str = "init"
    workflow_step: str = ""
    next_action: dict[str, Any] = field(default_factory=dict)
    validation_state: str = ValidationState.PENDING
    current_context: dict[str, str] = field(default_factory=lambda: {"type": "IDLE", "id": ""})
    raw_content: str = ""

    def can_advance(self) -> bool:
        """Return True only if workflow transition is permitted."""
        return self.validation_state in (
            ValidationState.REVIEW_APPROVED,
            ValidationState.VALIDATED,
        )

    def to_markdown(self) -> str:
        lines = [
            "# Status",
            "",
            "## Phase",
            f"- **Current:** {self.phase}",
            "",
            "## Workflow Step",
            f"- **Current:** {self.workflow_step}",
            "",
            "## Current Context",
            f"- type: {self.current_context.get('type', 'IDLE')}",
            f"- id: {self.current_context.get('id', '')}",
            "",
            "## Next Action",
        ]
        prompt = self.next_action.get("prompt", "")
        lines.append(f"- **Prompt:** {prompt}")
        lines += [
            "",
            "## Validation",
            f"- **State:** {self.validation_state}",
            "",
        ]
        return "\n".join(lines)

    def set_next_prompt(self, prompt_id: str, prompt_text: str) -> None:
        self.next_action = {"prompt": prompt_id, "text": prompt_text}

    def set_current_context(self, context_type: str, context_id: str) -> None:
        self.current_context = {"type": context_type, "id": context_id}

    @property
    def task(self) -> str:
        """Backward compatibility for task identifier."""
        return self.current_context.get("id", "")

    @task.setter
    def task(self, value: str) -> None:
        """Backward compatibility to set task identifier."""
        self.current_context["id"] = value
