"""Prompt catalog loader and selector.

LAYER SEPARATION:
- SYSTEM LAYER module (ai-framework/orchestrator/)
- Reads prompt-catalog.md from ai-framework/templates/ (system authority)
- Enforces workflow rules on external PRODUCT LAYER projects

RULES:
- prompt-catalog.md is the ONLY source of truth
- If catalog is missing → system FAILS immediately
- NO fallback, NO hardcoded prompts, NO silent overrides
"""
import re
from pathlib import Path
from orchestrator.models.prompt import Prompt
from orchestrator.storage.file_manager import FileManager
from orchestrator.utils.logger import Logger


class PromptEngineError(Exception):
    """Raised when prompt-catalog.md is missing or invalid."""
    pass


class PromptEngine:
    """Loads prompt-catalog.md and determines the next required prompt.

    DETERMINISTIC BEHAVIOR:
    - Catalog must exist at ai-framework/templates/prompt-catalog.md
    - No defaults, no fallbacks
    """

    CATALOG_PATH = Path(__file__).resolve().parent.parent.parent / "templates" / "prompt-catalog.md"

    # VALID TRANSITIONS — state machine enforcement
    VALID_TRANSITIONS = {
        "": ["PROMPT-000"],
        "PROMPT-000": ["PROMPT-001", "PROMPT-000_CORRECTION"],
        "PROMPT-000_CORRECTION": ["PROMPT-001", "PROMPT-000_CORRECTION"],
        "PROMPT-001": ["PROMPT-002"],
        "PROMPT-001_CORRECTION": ["PROMPT-002"],
        "PROMPT-002": ["PROMPT-003", "PROMPT-001_CORRECTION"],
        "PROMPT-003": ["PROMPT-004"],
        "PROMPT-003_CORRECTION": ["PROMPT-004"],
        "PROMPT-004": ["PROMPT-005", "PROMPT-003_CORRECTION"],
        "PROMPT-005": ["PROMPT-001"],
        "PROMPT-100": ["PROMPT-101"],
        "PROMPT-101": [],
    }

    def __init__(self):
        self.prompts: dict[str, Prompt] = {}
        self._load_catalog()

    def _load_catalog(self) -> None:
        if not self.CATALOG_PATH.exists():
            Logger.error(f"CRITICAL: prompt-catalog.md not found at {self.CATALOG_PATH}")
            raise PromptEngineError(
                f"prompt-catalog.md is missing at {self.CATALOG_PATH}. "
                "System cannot operate without it."
            )

        raw = FileManager.read_text(self.CATALOG_PATH)
        if not raw.strip():
            raise PromptEngineError("prompt-catalog.md is empty.")

        self._parse_catalog(raw)

        if not self.prompts:
            raise PromptEngineError("prompt-catalog.md contains no valid prompts.")

        Logger.success(f"Loaded {len(self.prompts)} prompts from catalog.")

    def _parse_catalog(self, raw: str) -> None:
        """Parse prompt-catalog.md format.

        Expected format:
            PROMPT-XXX — Title
            ...content...
            ⸻
        """
        # Split by section separator (⸻ on its own line)
        sections = re.split(r"\n⸻\n", raw)

        for section in sections:
            section = section.strip()
            lines = section.splitlines()
            if not lines:
                continue

            # Find the prompt header line
            header_idx = None
            for i, line in enumerate(lines):
                if re.match(r"^PROMPT-[a-zA-Z0-9_-]+\s*—", line):
                    header_idx = i
                    break

            if header_idx is None:
                continue

            header = lines[header_idx]
            match = re.match(r"^(PROMPT-[a-zA-Z0-9_-]+)\s*—\s*(.+)$", header)
            if not match:
                continue

            prompt_id = match.group(1)
            title = match.group(2).strip()

            # Content is everything after header until next separator
            template_lines = lines[header_idx + 1:]
            # Strip empty lines at start/end
            while template_lines and template_lines[0].strip() == "":
                template_lines.pop(0)
            while template_lines and template_lines[-1].strip() == "":
                template_lines.pop()

            template = "\n".join(template_lines)

            self.prompts[prompt_id] = Prompt(
                id=prompt_id,
                title=title,
                phase="",
                task="",
                template=template,
            )

    def get_next_prompt(self, current_step: str) -> Prompt | None:
        """Return next prompt based on STRICT state machine transitions.

        FORBIDDEN:
        - jumping steps
        - skipping prompts
        - manual state editing
        """
        allowed = self.VALID_TRANSITIONS.get(current_step, [])
        if not allowed:
            return None
        # Only single linear next step allowed
        next_id = allowed[0]
        return self.prompts.get(next_id)

    def get_prompt(self, prompt_id: str) -> Prompt | None:
        return self.prompts.get(prompt_id)

    def is_valid_transition(self, from_step: str, to_step: str) -> bool:
        """Explicit transition validation for state machine enforcement."""
        allowed = self.VALID_TRANSITIONS.get(from_step, [])
        return to_step in allowed
