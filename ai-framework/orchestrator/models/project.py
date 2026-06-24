"""Project data model."""
from pathlib import Path
from dataclasses import dataclass


@dataclass
class Project:
    """Represents a single project workspace."""

    name: str
    root_path: Path

    @property
    def ai_governance_path(self) -> Path:
        hidden = self.root_path / ".ai-governance"
        if hidden.exists():
            return hidden
        return self.root_path / "ai-governance"

    @property
    def requirements_path(self) -> Path:
        return self.ai_governance_path / "requirements"

    @property
    def status_file(self) -> Path:
        return self.ai_governance_path / "status.md"

    @property
    def reports_path(self) -> Path:
        return self.ai_governance_path / "reports"

    @property
    def prd_file(self) -> Path | None:
        candidates = [
            self.requirements_path / "PRD.md",
            self.requirements_path / "PRD-Mobile-App.md",
        ]
        for c in candidates:
            if c.exists():
                return c
        return None

    def is_valid(self) -> bool:
        return self.ai_governance_path.exists() and self.status_file.exists()
