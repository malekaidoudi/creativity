"""Project metadata manager — handles project-metadata.yaml.

LAYER: SYSTEM LAYER
RULES:
- All writes use AtomicWriter for crash safety.
"""
from pathlib import Path
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional
import yaml
from orchestrator.core.atomic_writer import AtomicWriter


@dataclass
class AgentConfig:
    name: str
    role: str
    model: str = ""


@dataclass
class ProjectMetadata:
    name: str
    created_at: str  # ISO datetime
    project_type: str = "SaaS"
    agents: dict[str, AgentConfig] = field(default_factory=dict)
    workflow_version: str = "3.0"
    status: str = "ACTIVE"
    last_checkpoint: str = ""
    active_context: dict = field(default_factory=lambda: {"type": "IDLE", "id": ""})
    source_prd_path: str = ""
    plan_iterations: dict[str, int] = field(default_factory=dict)
    dev_iterations: dict[str, int] = field(default_factory=dict)
    governance_schema_version: str = "3.4"

    def to_dict(self) -> dict:
        data = asdict(self)
        data["agents"] = {k: asdict(v) for k, v in self.agents.items()}
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "ProjectMetadata":
        agents_raw = data.pop("agents", {})
        agents = {k: AgentConfig(**v) for k, v in agents_raw.items()}
        return cls(agents=agents, **data)


class ProjectMetadataManager:
    """Reads and writes project-metadata.yaml at project root."""

    FILENAME = "project-metadata.yaml"

    @staticmethod
    def load(project_root: Path) -> Optional[ProjectMetadata]:
        path = project_root / ProjectMetadataManager.FILENAME
        if not path.exists():
            return None
        try:
            data = yaml.safe_load(path.read_text())
            return ProjectMetadata.from_dict(data)
        except Exception:
            return None

    @staticmethod
    def save(project_root: Path, metadata: ProjectMetadata) -> None:
        path = project_root / ProjectMetadataManager.FILENAME
        data = metadata.to_dict()
        AtomicWriter.write_yaml(path, data)

    @staticmethod
    def create(project_root: Path, name: str, project_type: str = "SaaS", source_prd_path: str = "") -> ProjectMetadata:
        """Create initial metadata for a new project."""
        metadata = ProjectMetadata(
            name=name,
            created_at=datetime.utcnow().isoformat() + "Z",
            project_type=project_type,
            workflow_version="3.0",
            status="ACTIVE",
            source_prd_path=source_prd_path,
        )
        ProjectMetadataManager.save(project_root, metadata)
        return metadata

    @staticmethod
    def update_checkpoint(project_root: Path, context_type: str, context_id: str) -> None:
        """Update last checkpoint and active context."""
        metadata = ProjectMetadataManager.load(project_root)
        if metadata:
            metadata.last_checkpoint = datetime.utcnow().isoformat() + "Z"
            metadata.active_context = {"type": context_type, "id": context_id}
            ProjectMetadataManager.save(project_root, metadata)
