"""Workflow state machine and transitions.

LAYER SEPARATION:
- SYSTEM LAYER module (ai-framework/orchestrator/)
- Controls workflow execution for external PRODUCT LAYER projects
- Reads/writes project status.md but NEVER contains project logic

RULES:
- ADVANCE is ONLY allowed if status.can_advance() is True
- NO jumping steps, NO skipping prompts
- Transitions are EXPLICITLY defined in PromptEngine.VALID_TRANSITIONS
- status.md (in Projects/) is the single source of truth
"""
from orchestrator.models.status import Status, ValidationState
from orchestrator.models.prompt import Prompt
from orchestrator.core.prompt_engine import PromptEngine
from orchestrator.core.validation_engine import ValidationEngine
from orchestrator.storage.file_manager import FileManager
from orchestrator.utils.logger import Logger


class WorkflowEngine:
    """Deterministic state machine for prompt workflow.

    ENFORCEMENT:
    - Every transition is validated against VALID_TRANSITIONS
    - advance() is blocked unless status.can_advance() returns True
    - No implicit behavior, no silent overrides
    """

    def __init__(self, prompt_engine: PromptEngine, validation_engine: ValidationEngine):
        self.prompt_engine = prompt_engine
        self.validation_engine = validation_engine

    def advance(self, status: Status) -> Status:
        """Advance workflow to next step.

        PRECONDITIONS:
        - status.can_advance() must be True
        - next transition must exist in VALID_TRANSITIONS

        POSTCONDITIONS:
        - workflow_step updated to next prompt
        - validation_state reset to PENDING
        - next_action updated
        """
        # 1. Validate preconditions
        can_advance, errors = self.validation_engine.validate_before_advance(status)
        if not can_advance:
            for e in errors:
                Logger.error(e)
            raise RuntimeError("Workflow advance blocked by validation.")

        # 2. Get next prompt
        next_prompt = self.prompt_engine.get_next_prompt(status.workflow_step)

        if next_prompt is None:
            # Workflow complete
            status.validation_state = ValidationState.COMPLETE
            status.set_next_prompt("", "")
            Logger.success("Workflow complete. No more prompts.")
            return status

        # 3. Validate transition explicitly
        if not self.prompt_engine.is_valid_transition(
            status.workflow_step, next_prompt.id
        ):
            raise RuntimeError(
                f"Invalid transition: {status.workflow_step} → {next_prompt.id}"
            )

        # 4. Apply transition
        status.workflow_step = next_prompt.id
        status.set_next_prompt(next_prompt.id, next_prompt.template)
        status.validation_state = ValidationState.PENDING

        Logger.success(f"Advanced to {next_prompt.id}")
        return status

    def get_context_for_prompt(self, status: Status, project) -> dict[str, str]:
        """Build context dict for prompt template rendering."""
        context = {
            "project_name": project.name,
            "current_phase": status.phase,
            "current_task": status.task,
        }

        prd = project.prd_file
        if prd:
            context["prd_content"] = FileManager.read_text(prd)

        return context
