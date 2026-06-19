"""Project discovery and loading.

LAYER SEPARATION:
- This module is part of the SYSTEM LAYER (ai-framework/orchestrator/)
- Projects are external entities in the PRODUCT LAYER (Projects/)
- ProjectLoader only DISCOVERS and READS project metadata
- It NEVER implements project logic or stores project code
"""
from pathlib import Path
from orchestrator.models.project import Project
from orchestrator.storage.file_manager import FileManager
from orchestrator.config.settings import Settings
from orchestrator.utils.logger import Logger


class ProjectLoader:
    """Discovers and loads external projects from the PRODUCT LAYER.

    Projects are isolated SaaS instances in creativity/Projects/.
    The orchestrator governs them but does NOT contain them.
    """

    def __init__(self, settings: Settings):
        self.settings = settings

    def list_projects(self) -> list[Project]:
        names = FileManager.list_projects(self.settings.projects_dir)
        return [self.load(name) for name in names]

    def load(self, name: str) -> Project:
        path = self.settings.get_project_path(name)
        return Project(name=name, root_path=path)

    def validate(self, project: Project) -> tuple[bool, list[str]]:
        errors = []
        if not project.ai_governance_path.exists():
            errors.append(f"Missing ai-governance/ directory")
        if not project.status_file.exists():
            errors.append(f"Missing {project.status_file.name}")
        if not project.requirements_path.exists():
            errors.append(f"Missing requirements/ directory")
        return (len(errors) == 0, errors)
