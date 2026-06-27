"""Application configuration settings.

LAYER SEPARATION:
- SYSTEM: ai-framework/ (orchestrator engine)
- PRODUCT: Projects/{name}/ (isolated SaaS instances)
"""
from pathlib import Path


class Settings:
    """Central configuration for the orchestrator SYSTEM LAYER.

    ai-framework/ = AI Operating System (engine)
    Projects/     = Product runtime instances (external, isolated)

    PATHS (fixed, deterministic, no override):
    - projects_dir:     creativity/Projects/      (product layer)
    - ai_framework_dir: creativity/ai-framework/    (system layer)
    """

    def __init__(self):
        self.root_path = Path(__file__).resolve().parent.parent.parent.parent
        # SYSTEM layer — the orchestrator itself
        self.ai_framework_dir = self.root_path / "ai-framework"
        # PRODUCT layer — external isolated projects, NEVER part of orchestrator
        self.projects_dir = self.root_path / "Projects"
        # Alias for interface layer compatibility (governance services expect projects_path)
        self.projects_path = self.projects_dir

    def get_project_path(self, project_name: str) -> Path:
        return self.projects_dir / project_name

    def get_ai_governance_path(self, project_name: str) -> Path:
        proj_path = self.get_project_path(project_name)
        hidden = proj_path / ".ai-governance"
        if hidden.exists():
            return hidden
        return proj_path / "ai-governance"

    def get_status_path(self, project_name: str) -> Path:
        return self.get_ai_governance_path(project_name) / "status.md"

    def get_requirements_path(self, project_name: str) -> Path:
        return self.get_ai_governance_path(project_name) / "requirements"

    def get_reports_path(self, project_name: str) -> Path:
        return self.get_ai_governance_path(project_name) / "reports"
