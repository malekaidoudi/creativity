"""status.md parser and updater.

LAYER SEPARATION:
- SYSTEM LAYER module (ai-framework/orchestrator/)
- Reads/writes status.md in external PRODUCT LAYER projects (Projects/{name}/ai-governance/)
- status.md is owned by the project but governed by the orchestrator

RULES:
- status.md is the SINGLE source of truth
- Validation state MUST be one of ValidationState constants
- Prevent corruption of structure
- All writes use AtomicWriter for crash safety
"""
import logging
import re
from pathlib import Path
from typing import Dict, Optional
from orchestrator.models.status import Status, ValidationState
from orchestrator.storage.file_manager import FileManager
from orchestrator.core.atomic_writer import AtomicWriter

logger = logging.getLogger(__name__)

# Valid validation states for enforcement
VALID_VALIDATION_STATES = frozenset({
    ValidationState.PENDING,
    ValidationState.SUBMITTED,
    ValidationState.REVIEW_APPROVED,
    ValidationState.VALIDATED,
    ValidationState.COMPLETE,
})


class StatusManager:
    """Parses and serializes status.md as a regenerable cache.

NOTE: The single source of truth is timeline-events.jsonl (append-only journal).
status.md is a CACHE that mirrors the latest CHECKPOINT_SAVED event.
It can be rebuilt at any time via CheckpointProjector.project().
"""

    @staticmethod
    def parse(path: Path) -> Status:
        raw = FileManager.read_text(path)
        status = Status(raw_content=raw)

        if not raw:
            return status

        # Parse using section-based approach
        sections = StatusManager._split_sections(raw)

        # Extract phase
        if "phase" in sections:
            status.phase = StatusManager._extract_field(sections["phase"], "Current") or ""

        # Extract workflow step
        if "workflow step" in sections:
            status.workflow_step = StatusManager._extract_field(sections["workflow step"], "Current") or ""

        # Extract current context (structured)
        if "current context" in sections:
            ctx = StatusManager._parse_context_section(sections["current context"])
            status.current_context = ctx

        # Extract next action
        if "next action" in sections:
            prompt = StatusManager._extract_field(sections["next action"], "Prompt")
            if prompt:
                status.next_action["prompt"] = prompt

        # Extract validation state with strict enforcement
        if "validation" in sections:
            state = StatusManager._extract_field(sections["validation"], "State")
            if state and state in VALID_VALIDATION_STATES:
                status.validation_state = state
            else:
                status.validation_state = ValidationState.PENDING
                if state:
                    logger.warning(f"Invalid validation state '{state}', defaulting to PENDING")

        return status

    @staticmethod
    def _split_sections(raw: str) -> Dict[str, str]:
        """Split markdown into sections by ## headers."""
        sections = {}
        current_header = None
        current_lines = []

        for line in raw.splitlines():
            header_match = re.match(r"^##\s+(.+)$", line)
            if header_match:
                # Save previous section
                if current_header:
                    sections[current_header.lower()] = "\n".join(current_lines)
                current_header = header_match.group(1).strip()
                current_lines = []
            elif current_header:
                current_lines.append(line)

        # Save last section
        if current_header:
            sections[current_header.lower()] = "\n".join(current_lines)

        return sections

    @staticmethod
    def _extract_field(section: str, field_name: str) -> Optional[str]:
        """Extract a field value from a section."""
        # Try patterns: "Field: value" or "- **Field:** value"
        patterns = [
            rf"^\s*{field_name}:\s*(.+)$",
            rf"^\s*-\s*\*\*{field_name}:\*\*\s*(.+)$",
            rf"^\s*\*\*{field_name}:\*\*\s*(.+)$",
            rf"^\s*-\s*{field_name}:\s*(.+)$",
        ]
        for line in section.splitlines():
            for pattern in patterns:
                match = re.match(pattern, line, re.IGNORECASE)
                if match:
                    return match.group(1).strip()
        return None

    @staticmethod
    def _parse_context_section(section: str) -> Dict[str, str]:
        """Parse current context section into type/id dict."""
        ctx = {"type": "IDLE", "id": ""}

        for line in section.splitlines():
            # Match "type: VALUE" or "- type: VALUE"
            type_match = re.match(r"^\s*-?\s*type:\s*(\w+)", line, re.IGNORECASE)
            if type_match:
                ctx["type"] = type_match.group(1).strip()
                continue

            # Match "id: VALUE" or "- id: VALUE"
            id_match = re.match(r"^\s*-?\s*id:\s*(.+)$", line, re.IGNORECASE)
            if id_match:
                ctx["id"] = id_match.group(1).strip()

        return ctx

    @staticmethod
    def write(path: Path, status: Status) -> None:
        AtomicWriter.write_text(path, status.to_markdown())
