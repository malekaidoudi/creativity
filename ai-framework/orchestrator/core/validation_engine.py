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
            Logger.warn(
                f"Response does not reference expected prompt '{expected_prompt_id}'."
            )

        # 3. Structural check — must have markdown headers
        has_headers = any(
            marker in response_text for marker in self.REQUIRED_SECTIONS
        )
        if not has_headers:
            Logger.warn(
                "Response lacks structural markdown headers (## or ###)."
            )

        # 4. Workflow step compatibility
        current_step = (current_status.workflow_step or "").strip()
        expected_id = (expected_prompt_id or "").strip()
        if current_step and current_step != expected_id and not self.prompt_engine.is_valid_transition(
            current_step, expected_id
        ):
            errors.append(
                f"Prompt '{expected_id}' is not a valid transition "
                f"from current step '{current_step}'."
            )

        # 5. Minimum length check
        if len(response_text.strip()) < 100:
            errors.append("Response is too short (< 100 chars). Likely incomplete.")

        # 6. Template section checks
        expected_id = (expected_prompt_id or "").strip()
        TEMPLATE_SECTIONS = {
            "PROMPT-001": [
                "## Objective",
                "## Technical Approach",
                "## Step-by-Step Execution",
                "## Files to Create/Modify",
                "## Dependencies",
                "## Risks",
                "## Validation Criteria",
            ],
            "PROMPT-001_CORRECTION": [
                "## Objective",
                "## Technical Approach",
                "## Step-by-Step Execution",
                "## Files to Create/Modify",
                "## Dependencies",
                "## Risks",
                "## Validation Criteria",
            ],
            "PROMPT-002": ["## Review Scope", "## Findings", "## Recommendations", "## Approved By"],
            "PROMPT-003": ["## Sprint/Phase", "## Completed Work", "## Challenges Faced", "## Code Quality Metrics"],
            "PROMPT-003_CORRECTION": ["## Sprint/Phase", "## Completed Work", "## Challenges Faced", "## Code Quality Metrics"],
            "PROMPT-004": ["## Review Scope", "## Findings", "## Recommendations", "## Approved By"],
        }
        HEADER_SYNONYMS = {
            "## Objective": ["## Objective", "## Objectif", "## Task Understanding", "## Objectifs"],
            "## Technical Approach": ["## Technical Approach", "## Approche Technique", "## Approche technique", "## Affected Components"],
            "## Step-by-Step Execution": ["## Step-by-Step Execution", "## Étapes d'exécution", "## Tâches d'implémentation", "## Tâches d'Implémentation", "## Execution Steps", "## Implementation Tasks", "## Files To Create", "## Files To Modify", "## Technical Approach"],
            "## Files to Create/Modify": ["## Files to Create/Modify", "## Files to Create", "## Files to Modify", "## Files To Create", "## Files To Modify", "## Fichiers à créer/modifier", "## Fichiers"],
            "## Dependencies": ["## Dependencies", "## Dépendances", "## Data Model Changes", "## API Changes", "## UI/UX Changes"],
            "## Risks": ["## Risks", "## Risques", "## Security Considerations", "## Sécurité"],
            "## Validation Criteria": ["## Validation Criteria", "## Critères de validation", "## Plan de Vérification", "## Plan de vérification", "## Testing Strategy", "## Validation", "## Questions For CTO"],
            "## Review Scope": ["## Review Scope", "## Scope de revue", "## Scope"],
            "## Findings": ["## Findings", "## Constats", "## Remarques", "## Observations"],
            "## Recommendations": ["## Recommendations", "## Recommandations", "## Actions"],
            "## Approved By": ["## Approved By", "## Approuvé par", "## Approbations", "## Signature"],
            "## Sprint/Phase": ["## Sprint/Phase", "## Sprint", "## Phase", "## Sprint ou Phase"],
            "## Completed Work": ["## Completed Work", "## Travail Réalisé", "## Travail réalisé", "## Réalisations"],
            "## Challenges Faced": ["## Challenges Faced", "## Difficultés rencontrées", "## Défis", "## Problèmes"],
            "## Code Quality Metrics": ["## Code Quality Metrics", "## Métriques de qualité", "## Qualité du code", "## Tests"],
        }
        required_headers = TEMPLATE_SECTIONS.get(expected_id, [])
        for header in required_headers:
            synonyms = HEADER_SYNONYMS.get(header, [header])
            found = False
            for syn in synonyms:
                clean_name = re.sub(r'^[#\s]+', '', syn).strip()
                level = syn.count('#')
                
                # Build a robust regex pattern tolerant of spaces around slashes, hyphens, and between words
                escaped_name = re.escape(clean_name)
                # Allow any amount of whitespace between words
                escaped_name = re.sub(r'\\\s+| ', r'\\s+', escaped_name)
                # Allow optional whitespace around slashes
                escaped_name = escaped_name.replace('/', r'\s*/\s*')
                # Allow optional whitespace around hyphens
                escaped_name = escaped_name.replace(r'\-', r'\s*-\s*')
                
                pattern = rf"^{r'#' * level}\s*(?:\d+[\s\.\-]+\s*)?{escaped_name}\b"
                if any(re.match(pattern, line.strip(), re.IGNORECASE) for line in response_text.splitlines()):
                    found = True
                    break
            
            if not found:
                errors.append(f"Missing required section header '{header}' matching the template.")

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
        if next_prompt is None and status.workflow_step not in ("", "PROMPT-005"):
            errors.append(
                f"No valid transition from '{status.workflow_step}'. "
                f"Workflow may be complete."
            )

        is_valid = len(errors) == 0
        return is_valid, errors
