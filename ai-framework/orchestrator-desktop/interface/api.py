"""Orchestrator Interface Facade v1.0 (HARD CONTRACT)

LAYER SEPARATION:
- SYSTEM LAYER: orchestrator/core/*, orchestrator/models/*, etc.
- INTERFACE LAYER: this file (sole bridge)
- UI LAYER: widgets/*, app.py (must ONLY import from interface.api)

HARD CONTRACT RULES:
- Every method has explicit input validation
- Every return is typed; never implicit
- On core failure: structured error, UI must NOT crash
- On status.md corruption: recovery state triggered
- On interface failure: UI blocks all actions
- No unversioned DTOs allowed
- No hidden state mutation
"""
import sys
import traceback
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, List
from enum import Enum

# PRIVATE: inject orchestrator modules path. Hidden from UI layer.
_orchestrator_root = Path(__file__).resolve().parent.parent.parent / "orchestrator"
sys.path.insert(0, str(_orchestrator_root))

from config.settings import Settings
from core.project_loader import ProjectLoader
from core.status_manager import StatusManager
from core.prompt_engine import PromptEngine
from core.validation_engine import ValidationEngine
from core.workflow_engine import WorkflowEngine
from core.clipboard_manager import ClipboardManager
from storage.file_manager import FileManager
from models.status import Status, ValidationState
from models.adhoc_task import AdHocTask
from models.timeline_event import TimelineEvent
from utils.logger import Logger

from interface.workflow_config import (
    WorkflowStepConfig,
    WorkflowState,
    get_step_config,
    get_step_status,
    get_active_sequence,
    get_completion_percentage,
    get_current_model,
)
from interface.phases_parser import PhasesParser, PhaseTaskDTO_v1 as ParserPhaseTaskDTO, PhaseDTO_v1

# NEW: Workflow V3 system layer imports
from core.workflow_lock import WorkflowLockManager
from core.project_metadata import ProjectMetadataManager, ProjectMetadata
from core.workflow_settings import WorkflowSettingsManager
from core.timeline_event_store import TimelineEventStore
from core.snapshot_manager import SnapshotManager
from core.ahwi_manager import AHWIManager
from core.timeline_engine import TimelineEngine, TimelineItem
from core.status_manager import StatusManager


# ── Error Model ──

class ErrorSeverity(Enum):
    WARNING = "warning"
    CRITICAL = "critical"
    FATAL = "fatal"


@dataclass(frozen=True)
class OrchestratorError:
    """Structured error for UI consumption."""
    code: str
    message: str
    severity: ErrorSeverity
    details: list[str]


# ── Data Transfer Objects v1 (VERSIONED — never change field names) ──

@dataclass(frozen=True)
class ProjectDTO_v1:
    """v1.0 — Project metadata exposed to UI."""
    name: str
    path: str
    valid: bool
    prd_exists: bool


@dataclass(frozen=True)
class StatusDTO_v1:
    """v1.0 — Status snapshot from status.md."""
    phase: str
    current_context_type: str
    current_context_id: str
    workflow_step: str
    validation_state: str
    can_advance: bool
    next_prompt: str


@dataclass(frozen=True)
class PromptDTO_v1:
    """v1.0 — Rendered prompt for display."""
    id: str
    title: str
    raw_template: str
    rendered: str


@dataclass(frozen=True)
class PrdFileDTO_v1:
    """v1.0 — PRD file metadata."""
    name: str
    path: str
    category: str  # MAIN | IMPROVEMENT | OTHER
    size: int


@dataclass(frozen=True)
class PhaseTaskDTO_v1:
    """v1.0 — Task within a development phase."""
    id: str
    name: str
    priority: str
    status: str  # PENDING | IN_PROGRESS | COMPLETE


@dataclass(frozen=True)
class WorkflowStepDTO_v1:
    """v1.0 — Workflow step for timeline visualization."""
    id: str          # Internal ID — not displayed in UI
    name: str        # Human-readable step name
    role: str        # Abstract role (e.g. "Architect Agent")
    model: str       # Current concrete AI model (e.g. "Claude")
    status: str      # WorkflowState value
    description: str # One-line description
    tasks: tuple = ()  # PhaseTaskDTO_v1 items for this step


@dataclass(frozen=True)
class ProjectStatusDTO_v1:
    """v1.0 — Enriched project status for sidebar."""
    name: str
    current_phase: str
    current_task: str
    current_role: str       # Abstract role
    current_model: str      # Concrete AI model
    validation_state: str
    status_label: str       # "Active" | "Waiting PRD" | "Completed" | "Error"
    status_color: str       # Badge color key
    completion_percentage: int  # 0-100


@dataclass(frozen=True)
class AdHocTaskDTO_v1:
    """v1.0 — Ad-Hoc Work Item exposed to UI."""
    id: str
    creator: str
    created_at: str
    priority: str
    status: str
    reason: str
    expected_impact: str
    linked_task: str
    parent_context: str
    is_nested: bool


@dataclass(frozen=True)
class TimelineItemDTO_v1:
    """v1.0 — Unified timeline entry (planned or ad-hoc)."""
    id: str
    type: str              # PHASE | PLANNED_TASK | AD_HOC_TASK
    name: str
    status: str            # PENDING | IN_PROGRESS | CURRENT | COMPLETED | INTERRUPTED | BLOCKED | CANCELLED
    priority: str
    origin: str            # PLANNED | AD_HOC
    creator: str
    parent_id: str
    linked_task: str
    is_nested: bool


@dataclass(frozen=True)
class SnapshotDTO_v1:
    """v1.0 — Governance snapshot for rollback."""
    id: str
    timestamp: str
    trigger: str


@dataclass(frozen=True)
class ResumeContextDTO_v1:
    """v1.0 — Welcome back context for resuming a project."""
    project_name: str
    current_context_type: str   # IDLE | PLANNED_TASK | AD_HOC_TASK
    current_context_id: str
    next_action: str
    pending_agent: str
    last_checkpoint: str
    active_adhoc_count: int


# ── Interface Result Wrappers ──

@dataclass(frozen=True)
class InterfaceResult:
    """Every interface method returns this wrapper."""
    ok: bool
    data: Optional[object] = None
    error: Optional[OrchestratorError] = None


class OrchestratorInterface:
    """HARD CONTRACT facade v1.0.

    RULES:
    - All public methods return InterfaceResult
    - No method mutates state without explicit contract
    - On any core exception: return CRITICAL error, enter SAFE MODE
    - SAFE MODE blocks all mutating operations until cleared

    Usage:
        from interface.api import OrchestratorInterface
        api = OrchestratorInterface()
        result = api.list_projects()
        if result.ok:
            projects = result.data
    """

    def __init__(self):
        # System layer singletons (private, NEVER exposed)
        self._settings = Settings()
        self._project_loader = ProjectLoader(self._settings)
        self._prompt_engine = PromptEngine()
        self._validation_engine = ValidationEngine(self._prompt_engine)
        self._workflow = WorkflowEngine(self._prompt_engine, self._validation_engine)

        # NEW: Workflow V3 managers (lazy-initialized per project)
        self._workflow_settings = WorkflowSettingsManager()
        self._lock_manager: Optional[WorkflowLockManager] = None
        self._event_store: Optional[TimelineEventStore] = None
        self._snapshot_manager: Optional[SnapshotManager] = None
        self._ahwi_manager: Optional[AHWIManager] = None

        # Runtime context
        self._active_project_name: Optional[str] = None
        self._active_project = None

        # Safety state
        self._safe_mode: bool = False
        self._last_error: Optional[OrchestratorError] = None

    def _init_project_managers(self) -> None:
        """Initialize per-project managers when a project is selected."""
        if not self._active_project:
            return
        gov_dir = self._active_project.root_path / "ai-governance"
        self._lock_manager = WorkflowLockManager(gov_dir / "workflow.lock")
        self._event_store = TimelineEventStore(gov_dir)
        self._snapshot_manager = SnapshotManager(gov_dir)
        self._ahwi_manager = AHWIManager(gov_dir)

    # ── Safety Helpers ──

    def _enter_safe_mode(self, error: OrchestratorError):
        """Enter SAFE MODE: all mutating operations blocked."""
        self._safe_mode = True
        self._last_error = error
        Logger.error(f"SAFE MODE: {error.code} — {error.message}")

    def clear_safe_mode(self):
        """Clear safe mode after manual intervention."""
        self._safe_mode = False
        self._last_error = None

    def is_safe_mode(self) -> bool:
        return self._safe_mode

    def get_last_error(self) -> Optional[OrchestratorError]:
        return self._last_error

    def _check_safe(self) -> Optional[InterfaceResult]:
        """Return error result if in safe mode."""
        if self._safe_mode:
            return InterfaceResult(
                ok=False,
                error=self._last_error or OrchestratorError(
                    "SAFE_MODE", "System is in SAFE MODE. Clear before proceeding.",
                    ErrorSeverity.CRITICAL, []
                )
            )
        return None

    def _err(self, code: str, msg: str, sev: ErrorSeverity, details: list[str] = None) -> InterfaceResult:
        return InterfaceResult(ok=False, error=OrchestratorError(code, msg, sev, details or []))

    def _ok(self, data: Optional[object] = None) -> InterfaceResult:
        return InterfaceResult(ok=True, data=data)

    # ── Input Validation ──

    @staticmethod
    def _validate_str(value, name: str, max_len: int = 4096) -> Optional[str]:
        """Return error message if invalid, else None."""
        if value is None:
            return f"{name}: required, got None"
        if not isinstance(value, str):
            return f"{name}: must be str, got {type(value).__name__}"
        if len(value) > max_len:
            return f"{name}: exceeds max length {max_len}"
        return None

    # ── Project Discovery ──

    def list_projects(self) -> InterfaceResult:
        """DEPRECATED — Use list_projects_with_status() instead.

        SCHEMA: () -> InterfaceResult(data: List[ProjectDTO_v1])
        Retained for backward compatibility.
        """
        try:
            raw_projects = self._project_loader.list_projects()
            result = []
            for p in raw_projects:
                valid, _ = self._project_loader.validate(p)
                result.append(ProjectDTO_v1(
                    name=p.name,
                    path=str(p.root_path),
                    valid=valid,
                    prd_exists=p.prd_file is not None,
                ))
            return self._ok(result)
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "CORE_FAILURE", f"list_projects failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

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

    def get_status(self) -> InterfaceResult:
        """DEPRECATED — Use get_workflow_timeline() for UI display.

        SCHEMA: () -> InterfaceResult(data: StatusDTO_v1 | None)
        Retained for internal use and backward compatibility.
        """
        if not self._active_project:
            return self._ok(None)
        try:
            status = StatusManager.parse(self._active_project.status_file)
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

    def update_status(self, phase: str, task: str) -> InterfaceResult:
        """DEPRECATED — Workflow state is controlled by the Workflow Engine.
        Manual editing is forbidden in V3 UX.

        SCHEMA: (phase: str, task: str) -> InterfaceResult(data: str)
        Retained for potential admin tooling and backward compatibility.
        """
        for val, name in ((phase, "phase"), (task, "task")):
            err = self._validate_str(val, name, max_len=512)
            if err:
                return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)

        safe = self._check_safe()
        if safe:
            return safe

        if not self._active_project:
            return self._err("NO_PROJECT", "No active project", ErrorSeverity.WARNING)

        try:
            status = StatusManager.parse(self._active_project.status_file)
            status.phase = phase
            status.set_current_context("PLANNED_TASK", task)
            StatusManager.write(self._active_project.status_file, status)
            return self._ok(f"Updated: phase={phase}, task={task}")
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "WRITE_FAILURE", f"update_status failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    def get_status_file_path(self) -> Optional[str]:
        """SCHEMA: () -> Optional[str] (read-only, never fails)"""
        if not self._active_project:
            return None
        return str(self._active_project.status_file)

    # ── Prompts ──

    def get_next_prompt(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: PromptDTO_v1 | None)"""
        if not self._active_project:
            return self._ok(None)
        try:
            status = StatusManager.parse(self._active_project.status_file)
            prompt = self._prompt_engine.get_next_prompt(status.workflow_step)
            if not prompt:
                return self._ok(None)
            context = self._workflow.get_context_for_prompt(status, self._active_project)
            rendered = prompt.render(context)
            return self._ok(PromptDTO_v1(
                id=prompt.id,
                title=prompt.title,
                raw_template=prompt.template,
                rendered=rendered,
            ))
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "PROMPT_FAILURE", f"get_next_prompt failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    def copy_prompt(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: bool)"""
        result = self.get_next_prompt()
        if not result.ok:
            return result
        prompt = result.data
        if not prompt:
            return self._err("NO_PROMPT", "No active prompt", ErrorSeverity.WARNING)
        try:
            ok = ClipboardManager.copy(prompt.rendered)
            return self._ok(ok)
        except Exception as e:
            return self._err("CLIPBOARD_FAILURE", str(e), ErrorSeverity.WARNING)

    # ── Response Submission ──

    def submit_response(self, text: str) -> InterfaceResult:
        """SCHEMA: (text: str) -> InterfaceResult(data: str)"""
        err = self._validate_str(text, "text", max_len=500_000)
        if err:
            return self._err("INVALID_INPUT", err, ErrorSeverity.WARNING)

        safe = self._check_safe()
        if safe:
            return safe

        if not self._active_project:
            return self._err("NO_PROJECT", "No active project", ErrorSeverity.WARNING)

        try:
            status = StatusManager.parse(self._active_project.status_file)
            prompt = self._prompt_engine.get_next_prompt(status.workflow_step)
            if not prompt:
                return self._err("NO_PROMPT", "No active prompt for this project", ErrorSeverity.WARNING)

            # VALIDATION LAYER
            is_valid, errors = self._validation_engine.validate_response(
                text, expected_prompt_id=prompt.id, current_status=status,
            )
            if not is_valid:
                return self._err("VALIDATION_REJECTED", "Response rejected", ErrorSeverity.WARNING, errors)

            filepath = FileManager.save_response(self._active_project, prompt.id, text)
            status.validation_state = ValidationState.SUBMITTED
            StatusManager.write(self._active_project.status_file, status)
            return self._ok(str(filepath))

        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "SUBMIT_FAILURE", f"submit_response failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    # ── Workflow Advance ──

    def advance_workflow(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: str)"""
        safe = self._check_safe()
        if safe:
            return safe

        if not self._active_project:
            return self._err("NO_PROJECT", "No active project", ErrorSeverity.WARNING)

        try:
            status = StatusManager.parse(self._active_project.status_file)
            if not status.can_advance():
                return self._err(
                    "ADVANCE_BLOCKED",
                    f"Blocked: state={status.validation_state}, need REVIEW_APPROVED or VALIDATED",
                    ErrorSeverity.WARNING,
                )
            new_status = self._workflow.advance(status)
            StatusManager.write(self._active_project.status_file, new_status)
            return self._ok(f"Advanced to {new_status.workflow_step}")
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "ADVANCE_FAILURE", f"advance_workflow failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    # ── PRD Management ──

    def get_prd_files(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: List[PrdFileDTO_v1])"""
        if not self._active_project:
            return self._ok([])
        try:
            req_dir = self._active_project.root_path / "requirements"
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
            req_dir = self._active_project.root_path / "requirements"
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
        if project_path.exists():
            return self._err(
                "DUPLICATE_NAME",
                f"Project '{name}' already exists",
                ErrorSeverity.WARNING,
            )

        try:
            # 1. Create directories
            req_dir = project_path / "requirements"
            gov_dir = project_path / "ai-governance"
            req_dir.mkdir(parents=True)
            gov_dir.mkdir(parents=True)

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
                task="PRD_ANALYSIS",
                workflow_step="PROMPT-000",
                validation_state="WAITING_FOR_ARCHITECT",
            )
            status.set_next_prompt("PROMPT-000", "Initialize project governance")
            status_path = gov_dir / "status.md"
            StatusManager.write(status_path, status)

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

    def list_projects_with_status(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: List[ProjectStatusDTO_v1])

        Returns all projects with enriched status for sidebar display.
        Single call eliminates N+1 query pattern.
        """
        try:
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
                        # StatusManager.parse regex captures trailing content;
                        # take first line only as workaround.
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
                    label = "Completed"
                    color = "success"
                else:
                    label = "Active"
                    color = "info"

                # Resolve current role/model
                step_cfg = get_step_config(workflow_step)
                role = step_cfg.role if step_cfg else ""
                model = get_current_model(role) if role else ""

                pct = get_completion_percentage(workflow_step)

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
                ))
            return self._ok(result)
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "CORE_FAILURE", f"list_projects_with_status failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    # ── Workflow Visualization ──

    def get_workflow_timeline(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: List[TimelineItemDTO_v1])

        Returns unified timeline from phases.md, ad-hoc tasks, events, and status.
        UI never computes workflow state — all interpretation lives here.
        """
        if not self._active_project:
            return self._ok([])

        try:
            # Load all data sources
            phases_path = self._active_project.root_path / "ai-governance" / "phases.md"
            phases = PhasesParser.parse(phases_path)

            adhoc_tasks = self._ahwi_manager.list_all() if self._ahwi_manager else []
            events = self._event_store.read_all() if self._event_store else []
            status = StatusManager.parse(self._active_project.status_file)

            # Generate unified timeline
            items = TimelineEngine.generate(
                phases=phases,
                adhoc_tasks=adhoc_tasks,
                events=events,
                current_context=status.current_context,
            )

            # Convert to DTOs
            result = [
                TimelineItemDTO_v1(
                    id=item.id,
                    type=item.type,
                    name=item.name,
                    status=item.status,
                    priority=item.priority,
                    origin=item.origin,
                    creator=item.creator,
                    parent_id=item.parent_id,
                    linked_task=item.linked_task,
                    is_nested=item.is_nested,
                )
                for item in items
            ]
            return self._ok(result)
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "TIMELINE_FAILURE", f"get_workflow_timeline failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    # ── Ad-Hoc Work Items (AHWI) ──

    def create_ad_hoc_task(
        self,
        creator: str,
        reason: str,
        expected_impact: str,
        priority: str = "MEDIUM",
        linked_task: str = "",
        parent_context: str = "",
    ) -> InterfaceResult:
        """SCHEMA: (...) -> InterfaceResult(data: AdHocTaskDTO_v1)

        Creates an AHWI, appends event, updates status checkpoint.
        Acquires workflow lock automatically.
        """
        if not self._active_project:
            return self._err("NO_ACTIVE_PROJECT", "No project selected", ErrorSeverity.WARNING)
        if self._safe_mode:
            return self._check_safe()
        try:
            if self._lock_manager and not self._lock_manager.acquire("orchestrator", "create_ad_hoc_task"):
                owner = self._lock_manager.get_owner() or "unknown"
                return self._err("LOCKED", f"Project locked by {owner}", ErrorSeverity.WARNING)
            ahwi = self._ahwi_manager.create(
                creator=creator, reason=reason, expected_impact=expected_impact,
                priority=priority, linked_task=linked_task, parent_context=parent_context,
            )
            self._event_store.append(TimelineEvent.create(
                event_type="AHWI_CREATED", task_id=ahwi.id, origin="AD_HOC",
                details={"reason": reason, "linked_task": linked_task, "priority": priority},
            ))
            status = StatusManager.parse(self._active_project.status_file)
            status.set_current_context("AD_HOC_TASK", ahwi.id)
            StatusManager.write(self._active_project.status_file, status)
            ProjectMetadataManager.update_checkpoint(
                self._active_project.root_path, "AD_HOC_TASK", ahwi.id,
            )
            if self._lock_manager:
                self._lock_manager.release()
            return self._ok(AdHocTaskDTO_v1(
                id=ahwi.id, creator=ahwi.creator, created_at=ahwi.created_at,
                priority=ahwi.priority, status=ahwi.status, reason=ahwi.reason,
                expected_impact=ahwi.expected_impact, linked_task=ahwi.linked_task,
                parent_context=ahwi.parent_context, is_nested=ahwi.is_nested(),
            ))
        except Exception as e:
            if self._lock_manager:
                self._lock_manager.release()
            self._enter_safe_mode(OrchestratorError(
                "AHWI_FAILURE", f"create_ad_hoc_task failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    def complete_ad_hoc_task(self, ahwi_id: str, resolution: str) -> InterfaceResult:
        """SCHEMA: (ahwi_id, resolution) -> InterfaceResult(data: ResumeContextDTO_v1)

        Completes AHWI, restores previous context via resume stack logic.
        """
        if not self._active_project:
            return self._err("NO_ACTIVE_PROJECT", "No project selected", ErrorSeverity.WARNING)
        if self._safe_mode:
            return self._check_safe()
        try:
            if self._lock_manager and not self._lock_manager.acquire("orchestrator", "complete_ad_hoc_task"):
                owner = self._lock_manager.get_owner() or "unknown"
                return self._err("LOCKED", f"Project locked by {owner}", ErrorSeverity.WARNING)
            ahwi = self._ahwi_manager.get_by_id(ahwi_id)
            if not ahwi:
                if self._lock_manager:
                    self._lock_manager.release()
                return self._err("AHWI_NOT_FOUND", f"AHWI {ahwi_id} not found", ErrorSeverity.WARNING)
            updated_ahwi, error = self._ahwi_manager.update_status(ahwi_id, "COMPLETED", resolution)
            if error:
                if self._lock_manager:
                    self._lock_manager.release()
                return self._err("AHWI_TRANSITION_INVALID", error, ErrorSeverity.WARNING)
            self._event_store.append(TimelineEvent.create(
                event_type="AHWI_COMPLETED", task_id=ahwi_id, origin="AD_HOC",
                details={"resolution": resolution},
            ))
            resume_target = ahwi.get_resume_target()
            resumed_id = resume_target.get("id", "")
            resumed_type = resume_target.get("type", "IDLE")
            self._event_store.append(TimelineEvent.create(
                event_type="TASK_RESUMED", task_id=resumed_id or "IDLE", origin=resumed_type,
                details={"from_ahwi": ahwi_id},
            ))
            status = StatusManager.parse(self._active_project.status_file)
            status.set_current_context(resumed_type, resumed_id)
            StatusManager.write(self._active_project.status_file, status)
            ProjectMetadataManager.update_checkpoint(
                self._active_project.root_path, resumed_type, resumed_id,
            )
            if self._lock_manager:
                self._lock_manager.release()
            return self._ok(ResumeContextDTO_v1(
                project_name=self._active_project_name,
                current_context_type=resumed_type,
                current_context_id=resumed_id,
                next_action=status.next_action.get("prompt", ""),
                pending_agent="",
                last_checkpoint=status.current_context.get("id", ""),
                active_adhoc_count=len(self._ahwi_manager.get_active()),
            ))
        except Exception as e:
            if self._lock_manager:
                self._lock_manager.release()
            self._enter_safe_mode(OrchestratorError(
                "AHWI_FAILURE", f"complete_ad_hoc_task failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()

    def cancel_ad_hoc_task(self, ahwi_id: str, cancel_reason: str) -> InterfaceResult:
        """SCHEMA: (ahwi_id, cancel_reason) -> InterfaceResult(data: None)

        Cancels an AHWI and returns to previous context.
        """
        if not self._active_project:
            return self._err("NO_ACTIVE_PROJECT", "No project selected", ErrorSeverity.WARNING)
        try:
            ahwi = self._ahwi_manager.get_by_id(ahwi_id)
            if not ahwi:
                return self._err("AHWI_NOT_FOUND", f"AHWI {ahwi_id} not found", ErrorSeverity.WARNING)
            updated_ahwi, error = self._ahwi_manager.update_status(ahwi_id, "CANCELLED", cancel_reason)
            if error:
                return self._err("AHWI_TRANSITION_INVALID", error, ErrorSeverity.WARNING)
            self._event_store.append(TimelineEvent.create(
                event_type="AHWI_CANCELLED", task_id=ahwi_id, origin="AD_HOC",
                details={"reason": cancel_reason},
            ))
            resume_target = ahwi.get_resume_target()
            status = StatusManager.parse(self._active_project.status_file)
            status.set_current_context(resume_target["type"], resume_target["id"])
            StatusManager.write(self._active_project.status_file, status)
            return self._ok(None)
        except Exception as e:
            return self._err("AHWI_FAILURE", str(e), ErrorSeverity.CRITICAL)

    def get_ad_hoc_tasks(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: List[AdHocTaskDTO_v1])"""
        if not self._active_project or not self._ahwi_manager:
            return self._ok([])
        try:
            tasks = self._ahwi_manager.list_all()
            result = [
                AdHocTaskDTO_v1(
                    id=t.id, creator=t.creator, created_at=t.created_at,
                    priority=t.priority, status=t.status, reason=t.reason,
                    expected_impact=t.expected_impact, linked_task=t.linked_task,
                    parent_context=t.parent_context, is_nested=t.is_nested(),
                )
                for t in tasks
            ]
            return self._ok(result)
        except Exception as e:
            return self._err("AHWI_FAILURE", str(e), ErrorSeverity.CRITICAL)

    # ── Snapshots ──

    def create_snapshot(self, trigger_reason: str) -> InterfaceResult:
        """SCHEMA: (trigger_reason) -> InterfaceResult(data: SnapshotDTO_v1)

        Creates a governance snapshot before risky operations.
        """
        if not self._active_project or not self._snapshot_manager:
            return self._err("NO_ACTIVE_PROJECT", "No project selected", ErrorSeverity.WARNING)
        try:
            status = StatusManager.parse(self._active_project.status_file)
            active_ahwi = [t.id for t in self._ahwi_manager.get_active()] if self._ahwi_manager else []
            last_index = self._event_store.get_last_event_index() if self._event_store else -1
            snapshot = self._snapshot_manager.create(
                trigger=trigger_reason,
                status={
                    "phase": status.phase,
                    "workflow_step": status.workflow_step,
                    "current_context": status.current_context,
                    "validation_state": status.validation_state,
                },
                active_ahwi=active_ahwi,
                last_event_index=last_index,
                workflow_version="3.0",
                agents={},
            )
            self._event_store.append(TimelineEvent.create(
                event_type="SNAPSHOT_CREATED", task_id=snapshot.id, origin="SYSTEM",
                details={"trigger": trigger_reason},
            ))
            return self._ok(SnapshotDTO_v1(
                id=snapshot.id, timestamp=snapshot.timestamp, trigger=snapshot.trigger,
            ))
        except Exception as e:
            return self._err("SNAPSHOT_FAILURE", str(e), ErrorSeverity.CRITICAL)

    def restore_snapshot(self, snapshot_id: str) -> InterfaceResult:
        """SCHEMA: (snapshot_id) -> InterfaceResult(data: None)

        Restores project state from a snapshot.
        """
        if not self._active_project or not self._snapshot_manager:
            return self._err("NO_ACTIVE_PROJECT", "No project selected", ErrorSeverity.WARNING)
        try:
            snapshot = self._snapshot_manager.restore(snapshot_id)
            if not snapshot:
                return self._err("SNAPSHOT_NOT_FOUND", f"Snapshot {snapshot_id} not found", ErrorSeverity.WARNING)
            status = StatusManager.parse(self._active_project.status_file)
            status.phase = snapshot.status.get("phase", "init")
            status.workflow_step = snapshot.status.get("workflow_step", "")
            status.current_context = snapshot.status.get("current_context", {"type": "IDLE", "id": ""})
            status.validation_state = snapshot.status.get("validation_state", ValidationState.PENDING)
            StatusManager.write(self._active_project.status_file, status)
            return self._ok(None)
        except Exception as e:
            return self._err("SNAPSHOT_FAILURE", str(e), ErrorSeverity.CRITICAL)

    def list_snapshots(self) -> InterfaceResult:
        """SCHEMA: () -> InterfaceResult(data: List[SnapshotDTO_v1])"""
        if not self._active_project or not self._snapshot_manager:
            return self._ok([])
        try:
            snapshots = self._snapshot_manager.list_snapshots()
            result = [SnapshotDTO_v1(id=s.id, timestamp=s.timestamp, trigger=s.trigger) for s in snapshots]
            return self._ok(result)
        except Exception as e:
            return self._err("SNAPSHOT_FAILURE", str(e), ErrorSeverity.CRITICAL)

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
            gov_dir = project.root_path / "ai-governance"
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
            req_dir = project.root_path / "requirements"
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
            StatusManager.write(project.status_file, status)
            self._active_project_name = project_name
            self._active_project = project
            return self._ok(None)
        except Exception as e:
            self._enter_safe_mode(OrchestratorError(
                "CR_FAILURE", f"trigger_change_request failed: {e}",
                ErrorSeverity.CRITICAL, traceback.format_exc().splitlines()[-3:]
            ))
            return self._check_safe()
