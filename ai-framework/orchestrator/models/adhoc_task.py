"""Ad-Hoc Work Item (AHWI) data model.

LAYER: SYSTEM LAYER
RULES:
- Self-contained: all interruption relationships are stored in the AHWI file.
- Resume logic: parent_context > linked_task > IDLE.
"""
from dataclasses import dataclass
from datetime import datetime


@dataclass
class AdHocTask:
    """Represents any work outside the original project plan."""
    id: str                    # "AHWI-001"
    creator: str               # Agent that created it (e.g. "claude-cto")
    created_at: str            # ISO datetime
    priority: str              # LOW | MEDIUM | HIGH | CRITICAL
    reason: str                # Why created
    expected_impact: str       # Expected outcome
    status: str                # OPEN | IN_PROGRESS | BLOCKED | COMPLETED | CANCELLED
    resolution: str            # How resolved (filled on completion)
    linked_task: str           # Interrupted planned task (optional, e.g. "TASK-06-05")
    parent_context: str        # Parent AHWI for nesting (optional, e.g. "AHWI-001")
    custom_prompt: str = ""    # Custom prompt / instruction (optional)

    def get_resume_target(self) -> dict:
        """Returns the context to resume after completing this AHWI.

        Priority: parent_context > linked_task > IDLE
        """
        if self.parent_context:
            return {"type": "AD_HOC_TASK", "id": self.parent_context}
        elif self.linked_task:
            return {"type": "PLANNED_TASK", "id": self.linked_task}
        else:
            return {"type": "IDLE", "id": ""}

    def is_nested(self) -> bool:
        return bool(self.parent_context)

    def can_complete(self) -> bool:
        return self.status in ("IN_PROGRESS", "BLOCKED")

    def to_markdown(self) -> str:
        lines = [
            "---",
            f"id: {self.id}",
            f"creator: {self.creator}",
            f"created_at: {self.created_at}",
            f"priority: {self.priority}",
            f"status: {self.status}",
            f"linked_task: {self.linked_task or ''}",
            f"parent_context: {self.parent_context or ''}",
            "---",
            "",
            "## Reason",
            self.reason,
            "",
            "## Expected Impact",
            self.expected_impact,
            "",
            "## Custom Prompt",
            self.custom_prompt or "",
            "",
            "## Resolution",
            self.resolution or "<!-- Filled when status becomes COMPLETED -->",
            "",
        ]
        return "\n".join(lines)

    @classmethod
    def from_markdown(cls, text: str, ahwi_id: str) -> "AdHocTask":
        """Parse AHWI from markdown text."""
        import re
        frontmatter_match = re.search(r"^---\n(.*?)\n---", text, re.DOTALL)
        if not frontmatter_match:
            raise ValueError(f"No frontmatter found in AHWI {ahwi_id}")

        fm = frontmatter_match.group(1)
        data = {}
        for line in fm.splitlines():
            if ":" in line:
                key, val = line.split(":", 1)
                data[key.strip()] = val.strip()

        # Parse sections by ## header
        sections = {}
        current_header = None
        current_lines = []
        for line in text.splitlines():
            # Skip frontmatter lines
            if line.startswith("---") or (not current_header and ":" in line):
                continue
            header_match = re.match(r"^##\s+(.+)$", line)
            if header_match:
                if current_header:
                    sections[current_header.lower()] = "\n".join(current_lines).strip()
                current_header = header_match.group(1).strip()
                current_lines = []
            elif current_header:
                current_lines.append(line)
        if current_header:
            sections[current_header.lower()] = "\n".join(current_lines).strip()

        return cls(
            id=ahwi_id,
            creator=data.get("creator", ""),
            created_at=data.get("created_at", datetime.utcnow().isoformat() + "Z"),
            priority=data.get("priority", "MEDIUM"),
            reason=sections.get("reason", ""),
            expected_impact=sections.get("expected impact", ""),
            status=data.get("status", "OPEN"),
            resolution=sections.get("resolution", ""),
            linked_task=data.get("linked_task", ""),
            parent_context=data.get("parent_context", ""),
            custom_prompt=sections.get("custom prompt", ""),
        )
