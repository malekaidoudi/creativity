"""Local filesystem storage operations."""
from pathlib import Path
from datetime import datetime

from orchestrator.models.project import Project
from orchestrator.core.atomic_writer import AtomicWriter


class FileManager:
    """Handles all file I/O for the orchestrator."""

    @staticmethod
    def read_text(path: Path) -> str:
        if not path.exists():
            return ""
        return path.read_text(encoding="utf-8")

    @staticmethod
    def write_text(path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    @staticmethod
    def ensure_dir(path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def list_projects(projects_dir: Path) -> list[str]:
        if not projects_dir.exists():
            return []
        return [
            p.name
            for p in projects_dir.iterdir()
            if p.is_dir() and (
                (p / "ai-governance" / "status.md").exists() or
                (p / ".ai-governance" / "status.md").exists()
            )
        ]

    @staticmethod
    def save_response(project: Project, prompt_id: str, response_text: str) -> Path:
        reports_dir = project.reports_path / "reponses"
        reports_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{prompt_id}_{timestamp}.md"
        filepath = reports_dir / filename
        AtomicWriter.write_text(
            filepath,
            f"# Response: {prompt_id}\n\n**Timestamp:** {timestamp}\n\n---\n\n{response_text}\n",
        )
        return filepath
