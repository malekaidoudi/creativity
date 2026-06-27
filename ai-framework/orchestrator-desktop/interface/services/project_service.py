"""Project domain.

Covers project discovery/selection, scalar status (checkpoint) access, PRD file
management, project creation & enriched listing, resume context, and change
requests. Implemented as a mixin consumed by OrchestratorInterface; relies on
shared facade state (self._active_project, self._active_project_name,
self._project_loader, self._settings) and helpers (self._ok / self._err /
self._check_safe / self._enter_safe_mode / self._validate_str /
self._init_project_managers).

LAYER: INTERFACE LAYER
"""
import traceback
from pathlib import Path
from typing import Optional

from core.status_manager import StatusManager
from core.checkpoint_projector import CheckpointProjector
from core.project_metadata import ProjectMetadataManager
from core.timeline_event_store import TimelineEventStore
from core.ahwi_manager import AHWIManager
from models.status import Status, ValidationState
from models.timeline_event import TimelineEvent
from interface.workflow_config import (
    get_step_config,
    get_current_model,
    get_completion_percentage,
)
from interface.contracts import ErrorSeverity, OrchestratorError, InterfaceResult
from interface.dtos import (
    ProjectDTO_v1,
    StatusDTO_v1,
    PrdFileDTO_v1,
    ProjectStatusDTO_v1,
    ResumeContextDTO_v1,
)


class ProjectMixin:
    """Project discovery, status, PRD, lifecycle, resume and change requests."""

    # ── Role-Based Governance File Generation (v3.3.4) ──

    @staticmethod
    def _generate_role_based_governance_files(gov_dir: Path, description: str) -> None:
        """Generate rules/skills with base+delta inheritance.

        Copies global base files from ``ai-framework/claude/`` then generates
        role-specific overrides. Local delta files (``rules.local.md``,
        ``skills.local.md``) are created empty for project-specific additions.
        The ``MissionManager`` merges base + local when compiling dossiers.
        """
        import re
        from core.team_manager import DEFAULT_PROFILES

        rules_dir = gov_dir / "rules"
        skills_dir = gov_dir / "skills"
        rules_dir.mkdir(parents=True, exist_ok=True)
        skills_dir.mkdir(parents=True, exist_ok=True)

        framework_root = Path(__file__).resolve().parent.parent.parent.parent

        # ── 1. Base rules & skills (global inheritance) ──
        global_rules = framework_root / "claude" / "rules.md"
        global_skills = framework_root / "claude" / "skills.md"

        if global_rules.exists():
            (rules_dir / "rules.md").write_text(global_rules.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            (rules_dir / "rules.md").write_text("# Developer Agent — Project Rules\n\n> Base rules missing.\n", encoding="utf-8")

        if global_skills.exists():
            (skills_dir / "skills.md").write_text(global_skills.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            (skills_dir / "skills.md").write_text("# Required Skills — Common\n\n> Base skills missing.\n", encoding="utf-8")

        # ── 2. Local delta files (project overrides) ──
        local_rules_path = rules_dir / "rules.local.md"
        if not local_rules_path.exists():
            local_rules_path.write_text(
                "# Local Project Rules (Delta)\n\n"
                "> This file contains project-specific rule overrides.\n"
                "> It is merged with the global base `rules.md` by MissionManager.\n\n",
                encoding="utf-8",
            )

        local_skills_path = skills_dir / "skills.local.md"
        if not local_skills_path.exists():
            local_skills_path.write_text(
                "# Local Project Skills (Delta)\n\n"
                "> This file contains project-specific skill additions.\n"
                "> It is merged with the global base `skills.md` by MissionManager.\n\n",
                encoding="utf-8",
            )

        # ── 3. Parse template for role-specific examples ──
        template_path = framework_root / "templates" / "developer-rules-template.md"
        template_text = template_path.read_text(encoding="utf-8") if template_path.exists() else ""

        sections: dict[str, list[str]] = {}
        current_key: str | None = None
        for line in template_text.splitlines():
            m = re.match(r"^(##\s+\d+\.\s+.+)$", line)
            if m:
                current_key = m.group(1).strip()
                sections[current_key] = []
            elif current_key is not None:
                sections[current_key].append(line)

        # ── 4. Role-specific rules from section 6 ──
        role_examples = {
            "backend": ("Backend Rules", "rules.backend.md"),
            "frontend": ("Frontend Rules", "rules.frontend.md"),
            "mobile": ("Mobile Rules", "rules.mobile.md"),
        }
        section_6_text = "\n".join(sections.get("## 6. Role-Specific Rules (Project Override)", []))

        for role, (example_name, file_name) in role_examples.items():
            mobile_hint = any(kw in description.lower() for kw in (
                "mobile", "react native", "expo", "ios", "android",
            ))
            if role == "mobile" and not mobile_hint:
                continue

            pattern = rf"###\s+Example:\s+{re.escape(example_name)}\s+\(`{re.escape(file_name)}`\)(.*?)(?=###\s+Example:|##\s+\d+\.|---\s*$)"
            match = re.search(pattern, section_6_text, re.DOTALL)
            if match:
                content = match.group(1).strip()
                role_lines = [f"# {example_name}\n", content, ""]
                (rules_dir / file_name).write_text("\n".join(role_lines), encoding="utf-8")
            else:
                (rules_dir / file_name).write_text(
                    f"# {example_name}\n\n> Generated from system template.\n",
                    encoding="utf-8",
                )

        # ── 5. Role-specific skills from DEFAULT_PROFILES ──
        mobile_hint = any(kw in description.lower() for kw in (
            "mobile", "react native", "expo", "ios", "android",
        ))
        for profile in DEFAULT_PROFILES:
            if profile.role in ("backend", "frontend", "mobile"):
                if profile.role == "mobile" and not mobile_hint:
                    continue
                lines = [f"# Required Skills — {profile.name}\n"]
                for skill in profile.expertise:
                    lines.append(f"- {skill}")
                lines.append("")
                (skills_dir / f"skills.{profile.role}.md").write_text(
                    "\n".join(lines), encoding="utf-8"
                )

    # ── Project Discovery ──

    def select_project(self, name: str) -> InterfaceResult:
        """SCHEMA: (name: str) -> InterfaceResult(data: bool)"""
        err = self._validate_str(name, "name", max_len=256)
        if err:
            return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)

        safe = self._check_safe()
        if safe:
            return safe

        try:
            project = self._project_loader.load(name)
            valid, errors = self._project_loader.validate(project)
            if not valid:
                return self._err("PROJECT_INVALID", f"Project '{name}' invalid", ErrorSeverity.WARNING, errors)
            self._active_project_name = name
            self._active_project = project
            self._init_project_managers()
            return self._ok(True)
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "CORE_FAILURE", f"select_project failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    def get_active_project_name(self) -> Optional[str]:
        """SCHEMA: () -> Optional[str] (read-only, never fails)"""
        return self._active_project_name

    # ── Status (read/write through Interface only) ──

    def get_checkpoint(self) -> InterfaceResult:
        """Canonical accessor for the active project's scalar checkpoint state.

        Returns the lightweight workflow checkpoint (phase, workflow_step,
        validation_state, can_advance, current_context, next_prompt) as a
        StatusDTO_v1. Distinct from get_workflow_timeline(), which returns the
        full timeline of phases/tasks for visual display.

        SCHEMA: () -> InterfaceResult(data: StatusDTO_v1 | None)
        """
        if not self._active_project:
            return self._ok(None)
        try:
            # Read through the cache, auto-healing from the journal (source of
            # truth) when status.md is missing or has been cleared.
            status = self._read_status()
            next_action = status.next_action.get("prompt", "N/A") if status.next_action else "N/A"
            ctx_type = status.current_context.get("type", "IDLE")
            ctx_id = status.current_context.get("id", "")
            return self._ok(StatusDTO_v1(
                phase=(status.phase or "").split("\n")[0].strip(),
                current_context_type=ctx_type,
                current_context_id=ctx_id,
                workflow_step=(status.workflow_step or "").split("\n")[0].strip(),
                validation_state=(status.validation_state or "").split("\n")[0].strip() or "PENDING",
                can_advance=status.can_advance(),
                next_prompt=next_action,
            ))
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "STATUS_CORRUPT", f"status.md unreadable: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    def get_status_file_path(self) -> Optional[str]:
        """SCHEMA: () -> Optional[str] (read-only, never fails)"""
        if not self._active_project:
            return None
        return str(self._active_project.status_file)

    # ── PRD Management ──

    def get_prd_files(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: List[PrdFileDTO_v1])"""
        if not self._active_project:
            return self._ok([])
        try:
            req_dir = self._active_project.requirements_path
            if not req_dir.exists():
                return self._ok([])
            result = []
            for f in sorted(req_dir.glob("*.md")):
                if not f.is_file():
                    continue
                name = f.name.lower()
                if name == "prd.md":
                    category = "MAIN"
                elif "improvement" in name or "enhancement" in name:
                    category = "IMPROVEMENT"
                else:
                    category = "OTHER"
                result.append(PrdFileDTO_v1(
                    name=f.name, path=str(f), category=category, size=f.stat().st_size,
                ))
            return self._ok(result)
        except Exception as e:
            return self._err("PRD_SCAN_FAILURE", str(e), ErrorSeverity.WARNING)

    def copy_prd_to_requirements(self, source_path: str) -> InterfaceResult:
        """SCHEMA: (source_path: str) -> InterfaceResult(data: str)"""
        err = self._validate_str(source_path, "source_path", max_len=4096)
        if err:
            return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)

        safe = self._check_safe()
        if safe:
            return safe

        if not self._active_project:
            return self._err("NO_PROJECT", "No active project", ErrorSeverity.WARNING)

        try:
            src = Path(source_path)
            req_dir = self._active_project.requirements_path
            req_dir.mkdir(parents=True, exist_ok=True)
            dest = req_dir / src.name
            if src.resolve() != dest.resolve():
                dest.write_text(src.read_text())
            return self._ok(str(dest))
        except Exception as e:
            return self._err("COPY_FAILURE", str(e), ErrorSeverity.WARNING)

    # ── Project Lifecycle ──

    def create_project(
        self, name: str, description: str, prd_path: str
    ) -> InterfaceResult:
        """SCHEMA: (name, description, prd_path) -> InterfaceResult(data: ProjectDTO_v1)

        Creates full project structure:
        - Projects/{name}/
        - requirements/
        - ai-governance/
        - ai-governance/status.md (initialized at PROMPT-000)
        """
        # Input validation
        err = self._validate_str(name, "name", max_len=64)
        if err:
            return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)
        err = self._validate_str(description, "description", max_len=4096)
        if err:
            return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)
        err = self._validate_str(prd_path, "prd_path", max_len=4096)
        if err:
            return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)

        safe = self._check_safe()
        if safe:
            return safe

        # Name validation: alphanumeric + hyphen only
        import re
        if not re.match(r"^[a-zA-Z0-9-]+$", name):
            return self._err(
                "INVALID_NAME",
                "Project name must be alphanumeric with hyphens only",
                ErrorSeverity.WARNING,
            )

        project_path = self._settings.get_project_path(name)
        # Check if project exists and has status.md (which defines a valid/active project)
        has_status = (
            (project_path / "ai-governance" / "status.md").exists() or
            (project_path / ".ai-governance" / "status.md").exists()
        )
        if project_path.exists() and has_status:
            return self._err(
                "DUPLICATE_NAME",
                f"Project '{name}' already exists",
                ErrorSeverity.WARNING,
            )

        try:
            # 1. Create directories
            gov_dir = project_path / ".ai-governance"
            req_dir = gov_dir / "requirements"
            gov_dir.mkdir(parents=True, exist_ok=True)
            req_dir.mkdir(parents=True, exist_ok=True)

            rules_dir = gov_dir / "rules"
            skills_dir = gov_dir / "skills"
            rules_dir.mkdir(parents=True, exist_ok=True)
            skills_dir.mkdir(parents=True, exist_ok=True)

            # v3.5.4 — Create optional directories so scoring doesn't penalise new projects
            for subdir in ["ad-hoc", "missions", "reports", "reports/plans", "reports/reviews", "reports/migrations"]:
                (gov_dir / subdir).mkdir(parents=True, exist_ok=True)

            # Create default local override files to avoid missing file warnings
            (rules_dir / "rules.local.md").write_text(
                "# Local Rules\n\nThis file contains project-specific local rule overrides.\n",
                encoding="utf-8"
            )
            (skills_dir / "skills.local.md").write_text(
                "# Local Skills\n\nThis file contains project-specific local skill overrides.\n",
                encoding="utf-8"
            )

            # Create .gitignore (keeping .ai-governance versioned, ignoring local virtual env / cache)
            gitignore_path = project_path / ".gitignore"
            gitignore_content = "venv/\n.venv/\n__pycache__/\n*.pyc\n.DS_Store\n"
            gitignore_path.write_text(gitignore_content, encoding="utf-8")

            # Create .dockerignore (excluding .ai-governance from build/deployment)
            dockerignore_path = project_path / ".dockerignore"
            dockerignore_content = ".ai-governance/\nai-governance/\n"
            dockerignore_path.write_text(dockerignore_content, encoding="utf-8")

            # 2. Copy initial PRD
            src = Path(prd_path)
            if not src.exists():
                return self._err(
                    "PRD_NOT_FOUND", f"Source PRD not found: {prd_path}", ErrorSeverity.WARNING
                )
            dest_prd = req_dir / "PRD.md"
            dest_prd.write_text(src.read_text())

            # 3. Create initial status.md
            from models.status import Status
            status = Status(
                phase="INITIALIZATION",
                workflow_step="",
                validation_state=ValidationState.PENDING,
            )
            status.set_current_context("PLANNED_TASK", "PRD_ANALYSIS")
            status.set_next_prompt("PROMPT-000", "Initialize project governance")
            status_path = gov_dir / "status.md"
            StatusManager.write(status_path, status)

            # Initialize project metadata
            from core.project_metadata import AgentConfig
            metadata = ProjectMetadataManager.create(project_path, name, source_prd_path=prd_path)
            metadata.agents = {
                "architect": AgentConfig(name="Claude", role="Architect Agent"),
                "developer": AgentConfig(name="Antigravity", role="Developer Agent")
            }
            ProjectMetadataManager.save(project_path, metadata)

            # Generate team architecture documents
            from core.team_manager import TeamManager
            team_mgr = TeamManager(gov_dir)
            team_mgr.generate_team_documents(version_tag="v3.1")

            # Generate role-based rules and skills (v3.3.4)
            self._generate_role_based_governance_files(gov_dir, description)

            # Log project creation event
            event_store = TimelineEventStore(gov_dir)
            event_store.append(TimelineEvent.create(
                event_type="PROJECT_INITIALIZED",
                task_id="SYSTEM",
                origin="SYSTEM",
                details={"description": "Project workspace initialized with hidden governance."}
            ))
            # Seed the authoritative checkpoint snapshot so the journal is the
            # source of truth from creation (status.md is just its cache).
            event_store.append(TimelineEvent.create(
                event_type=CheckpointProjector.CHECKPOINT_EVENT_TYPE,
                task_id=status.current_context.get("id", "") or "SYSTEM",
                origin="SYSTEM",
                details=CheckpointProjector.build_details(status),
            ))

            # 4. Return DTO
            project = self._project_loader.load(name)
            return self._ok(ProjectDTO_v1(
                name=name,
                path=str(project_path),
                valid=True,
                prd_exists=True,
            ))
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "CREATE_FAILURE", f"create_project failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    def delete_project(self, project_name: str) -> InterfaceResult:
        """SCHEMA: (project_name) -> InterfaceResult(data: None)

        Deletes the project folder from the filesystem.
        """
        err = self._validate_str(project_name, "project_name", max_len=256)
        if err:
            return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)
        try:
            project = self._project_loader.load(project_name)
            if not project:
                return self._err("PROJECT_NOT_FOUND", f"Project '{project_name}' not found", ErrorSeverity.WARNING)
            import shutil
            shutil.rmtree(project.root_path)
            if self._active_project_name == project_name:
                self._active_project_name = None
                self._active_project = None
            return self._ok(None)
        except Exception as e:
            return self._err("DELETE_FAILURE", str(e), ErrorSeverity.CRITICAL)

    def list_projects_with_status(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: List[ProjectStatusDTO_v1])

        Returns all projects with enriched status for sidebar display.
        Single call eliminates N+1 query pattern.
        v3.5.3: Injects Governance Compatibility Score (GCS) per project.
        """
        try:
            from orchestrator.core.governance_compatibility_manager import GovernanceCompatibilityManager
            raw_projects = self._project_loader.list_projects()
            result = []
            for p in raw_projects:
                valid, errors = self._project_loader.validate(p)
                prd_exists = p.prd_file is not None

                # Parse status if available
                phase = ""
                task = ""
                workflow_step = ""
                validation_state = ""
                if valid and p.status_file.exists():
                    try:
                        status = StatusManager.parse(p.status_file)
                        phase = (status.phase or "").split("\n")[0].strip()
                        task = status.current_context.get("id", "")
                        workflow_step = (status.workflow_step or "").split("\n")[0].strip()
                        validation_state = (status.validation_state or "").split("\n")[0].strip()
                    except Exception:
                        pass

                # Determine status label and color
                if not valid:
                    label = "Error"
                    color = "error"
                elif not prd_exists:
                    label = "Waiting PRD"
                    color = "warning"
                elif validation_state == "COMPLETE":
                    is_project_completed = True
                    try:
                        phases_path = p.ai_governance_path / "phases.md"
                        if phases_path.exists():
                            from interface.phases_parser import PhasesParser
                            from core.timeline_engine import TimelineEngine
                            from core.timeline_event_store import TimelineEventStore
                            
                            phases = PhasesParser.parse(phases_path)
                            event_store = TimelineEventStore(p.ai_governance_path)
                            events = event_store.read_all()
                            
                            status_obj = StatusManager.parse(p.status_file)
                            items = TimelineEngine.generate(phases, [], events, status_obj.current_context)
                            
                            has_uncompleted = any(item.type == "PLANNED_TASK" and item.status != "COMPLETED" for item in items)
                            if has_uncompleted:
                                is_project_completed = False
                    except Exception as e:
                        from utils.logger import Logger
                        Logger.error(f"Failed to check project completion in status list: {e}")

                    if is_project_completed:
                        label = "Completed"
                        color = "success"
                    else:
                        label = "Active"
                        color = "info"
                else:
                    label = "Active"
                    color = "info"

                # Resolve current role/model
                step_cfg = get_step_config(workflow_step)
                role = step_cfg.role if step_cfg else ""
                model = get_current_model(role) if role else ""

                pct = get_completion_percentage(workflow_step)

                # v3.5.3 — Governance Compatibility Score
                gcs = 0
                migration_needed = False
                schema_current = ""
                schema_target = ""
                try:
                    compat_mgr = GovernanceCompatibilityManager()
                    score = compat_mgr.get_score(p.root_path)
                    gcs = score.gcs
                    migration_needed = score.migration_needed
                    schema_current = score.schema_version_current
                    schema_target = score.schema_version_target
                except Exception as e:
                    from utils.logger import Logger
                    Logger.warn(f"GCS calculation failed for {p.name}: {e}")

                result.append(ProjectStatusDTO_v1(
                    name=p.name,
                    current_phase=phase,
                    current_task=task,
                    current_role=role,
                    current_model=model,
                    validation_state=validation_state,
                    status_label=label,
                    status_color=color,
                    completion_percentage=pct,
                    gcs=gcs,
                    migration_needed=migration_needed,
                    schema_version_current=schema_current,
                    schema_version_target=schema_target,
                ))
            return self._ok(result)
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "CORE_FAILURE", f"list_projects_with_status failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    # ── Resume Project ──

    def resume_project(self, project_name: str) -> InterfaceResult:
        """SCHEMA: (project_name) -> InterfaceResult(data: ResumeContextDTO_v1)

        Returns full resume context for a project.
        """
        err = self._validate_str(project_name, "project_name", max_len=256)
        if err:
            return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)
        try:
            project = self._project_loader.load(project_name)
            if not project:
                return self._err("PROJECT_NOT_FOUND", f"Project '{project_name}' not found", ErrorSeverity.WARNING)
            status = StatusManager.parse(project.status_file)
            ctx_type = status.current_context.get("type", "IDLE")
            ctx_id = status.current_context.get("id", "")
            metadata = ProjectMetadataManager.load(project.root_path)
            gov_dir = project.ai_governance_path
            ahwi_mgr = AHWIManager(gov_dir)
            active_count = len(ahwi_mgr.get_active())
            pending_agent = ""
            if metadata and metadata.agents:
                architect = metadata.agents.get("architect")
                if architect:
                    pending_agent = f"{architect.name} ({architect.role})"
            return self._ok(ResumeContextDTO_v1(
                project_name=project_name,
                current_context_type=ctx_type,
                current_context_id=ctx_id,
                next_action=status.next_action.get("prompt", ""),
                pending_agent=pending_agent,
                last_checkpoint=metadata.last_checkpoint if metadata else "",
                active_adhoc_count=active_count,
            ))
        except Exception as e:
            return self._err("RESUME_FAILURE", str(e), ErrorSeverity.CRITICAL)

    # ── Change Management ──

    def trigger_change_request(
        self, project_name: str, improvement_prd_path: str
    ) -> InterfaceResult:
        """SCHEMA: (project_name, improvement_prd_path) -> InterfaceResult(data: None)

        Stores improvement PRD and transitions workflow to change request lifecycle.
        """
        err = self._validate_str(project_name, "project_name", max_len=256)
        if err:
            return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)
        err = self._validate_str(improvement_prd_path, "improvement_prd_path", max_len=4096)
        if err:
            return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)
        safe = self._check_safe()
        if safe:
            return safe
        try:
            project = self._project_loader.load(project_name)
            valid, errors = self._project_loader.validate(project)
            if not valid:
                return self._err("PROJECT_INVALID", f"Project '{project_name}' invalid",
                                 ErrorSeverity.WARNING, errors)
            src = Path(improvement_prd_path)
            if not src.exists():
                return self._err("PRD_NOT_FOUND", f"File not found: {improvement_prd_path}",
                                 ErrorSeverity.WARNING)
            req_dir = project.requirements_path
            req_dir.mkdir(parents=True, exist_ok=True)
            dest = req_dir / src.name
            counter = 1
            stem = dest.stem
            suffix = dest.suffix
            while dest.exists():
                dest = req_dir / f"{stem}-{counter:03d}{suffix}"
                counter += 1
            dest.write_text(src.read_text())
            raw_status = StatusManager.parse(project.status_file)
            status = Status(
                phase=(raw_status.phase or "").split("\n")[0].strip() or "init",
                workflow_step=(raw_status.workflow_step or "").split("\n")[0].strip(),
                validation_state=(raw_status.validation_state or "").split("\n")[0].strip() or ValidationState.PENDING,
                current_context=dict(raw_status.current_context) if raw_status.current_context else {"type": "IDLE", "id": ""},
                next_action=dict(raw_status.next_action) if raw_status.next_action else {},
            )
            status.workflow_step = "PROMPT-100"
            status.validation_state = ValidationState.PENDING
            status.set_next_prompt("PROMPT-100", "Analyze change request impact")
            # Activate the project first so the checkpoint is journaled into its
            # own event store (journal = source of truth, status.md = cache).
            self._active_project_name = project_name
            self._active_project = project
            self._init_project_managers()
            self._write_status(status)
            return self._ok(None)
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "CR_FAILURE", f"trigger_change_request failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()
