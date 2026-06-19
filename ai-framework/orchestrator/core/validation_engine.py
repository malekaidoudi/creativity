"""AI Response validation layer.

LAYER SEPARATION:
- SYSTEM LAYER module (ai-framework/orchestrator/)
- Validates responses generated for external PRODUCT LAYER projects
- Ensures governance rules are met before writing to Projects/ files

RULES:
- Every AI response MUST be validated before storage
- Invalid/incomplete responses MUST be rejected
- Corrupted input MUST NOT update status.md
- Validation ensures: correct prompt ref, required sections, workflow compatibility
"""
import re
from typing import Any

from orchestrator.models.status import Status, ValidationState
from orchestrator.core.prompt_engine import PromptEngine
from orchestrator.utils.logger import Logger


class ValidationError(Exception):
    """Raised when an AI response fails validation."""
    pass


class ValidationEngine:
    """Validates AI responses before they are stored or used for state updates.

    ENFORCEMENT:
    - response must reference the correct PROMPT-XXX
    - response must contain required structural sections
    - response must be compatible with current workflow step
    """

    # Minimum required sections for any valid response
    REQUIRED_SECTIONS = ["##", "###"]

    def __init__(self, prompt_engine: PromptEngine):
        self.prompt_engine = prompt_engine

    def validate_response(
        self,
        response_text: str,
        expected_prompt_id: str,
        current_status: Status,
    ) -> tuple[bool, list[str]]:
        """Validate an AI response. Returns (is_valid, error_messages).

        RULES:
        - empty response → invalid
        - wrong prompt reference → invalid
        - no markdown headers → invalid
        - current step mismatch → invalid
        """
        errors: list[str] = []

        # 1. Non-empty check
        if not response_text or not response_text.strip():
            errors.append("Response is empty.")
            return False, errors

        # 2. Correct prompt reference check
        if expected_prompt_id not in response_text:
            # Allow if the response doesn't explicitly mention the prompt ID,
            # but warn. Strict mode: require mention.
            errors.append(
                f"Response does not reference expected prompt '{expected_prompt_id}'."
            )

        # 3. Structural check — must have markdown headers
        has_headers = any(
            marker in response_text for marker in self.REQUIRED_SECTIONS
        )
        if not has_headers:
            errors.append(
                "Response lacks structural markdown headers (## or ###)."
            )

        # 4. Workflow step compatibility
        current_step = current_status.workflow_step
        if current_step and not self.prompt_engine.is_valid_transition(
            current_step, expected_prompt_id
        ):
            errors.append(
                f"Prompt '{expected_prompt_id}' is not a valid transition "
                f"from current step '{current_step}'."
            )

        # 5. Minimum length check
        if len(response_text.strip()) < 100:
            errors.append("Response is too short (< 100 chars). Likely incomplete.")

        is_valid = len(errors) == 0
        if is_valid:
            Logger.success(f"Response for {expected_prompt_id} passed validation.")
        else:
            Logger.error(f"Response for {expected_prompt_id} FAILED validation.")
            for e in errors:
                Logger.error(f"  - {e}")

        return is_valid, errors

    def validate_before_advance(self, status: Status) -> tuple[bool, list[str]]:
        """Check if workflow can legally advance from current state.

        RULE:
        - advance is ONLY allowed if status.validation_state is
          REVIEW_APPROVED or VALIDATED
        """
        errors: list[str] = []

        if not status.can_advance():
            errors.append(
                f"Cannot advance: validation_state is '{status.validation_state}'. "
                f"Required: REVIEW_APPROVED or VALIDATED."
            )

        # Also verify the next transition exists
        next_prompt = self.prompt_engine.get_next_prompt(status.workflow_step)
        if next_prompt is None and status.workflow_step != "":
            errors.append(
                f"No valid transition from '{status.workflow_step}'. "
                f"Workflow may be complete."
            )

        is_valid = len(errors) == 0
        return is_valid, errors
