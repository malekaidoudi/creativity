"""Orchestrator Interface Facade v1.0 (HARD CONTRACT)

LAYER SEPARATION:
- SYSTEM LAYER: orchestrator/core/*, orchestrator/models/*, etc.
- INTERFACE LAYER: this file (sole bridge)
- UI LAYER: ui/* (must ONLY import from interface.api)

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
_orchestrator_parent = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(_orchestrator_parent))
_orchestrator_root = _orchestrator_parent / "orchestrator"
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

# Shared result/error contracts and versioned DTOs (also used by the service
# mixins below). Re-exported here so existing `from interface.api import ...`
# call sites keep working unchanged.
from interface.contracts import ErrorSeverity, OrchestratorError, InterfaceResult
from interface.dtos import (
    ProjectDTO_v1,
    StatusDTO_v1,
    PromptDTO_v1,
    PrdFileDTO_v1,
    PhaseTaskDTO_v1,
    WorkflowStepDTO_v1,
    ProjectStatusDTO_v1,
    AdHocTaskDTO_v1,
    TimelineItemDTO_v1,
    SnapshotDTO_v1,
    ResumeContextDTO_v1,
    AgentConfigDTO_v1,
    GovernanceHealthDTO_v1,
    DependencyNodeDTO_v1,
    DependencyEdgeDTO_v1,
    GovernanceCompatibilityReportDTO_v1,
    GovernanceScoreDTO_v1,
    TaskInterruptionDTO_v1,
    ValidationResultDTO_v1,
)
from interface.services.diagnostics_service import DiagnosticsMixin
from interface.services.github_service import GitHubMixin
from interface.services.timeline_service import TimelineMixin
from interface.services.ahwi_service import AHWIMixin
from interface.services.snapshot_service import SnapshotMixin
from interface.services.workflow_service import WorkflowMixin
from interface.services.project_service import ProjectMixin
from interface.services.team_service import TeamMixin
from interface.services.adoption_service import AdoptionMixin
from interface.services.design_service import DesignSystemMixin
from interface.services.ux_service import UXMixin
from interface.services.layout_service import LayoutMixin
from interface.services.theme_service import ThemeMixin
from interface.services.agent_config_service import AgentConfigMixin
from interface.services.governance_service import GovernanceMixin
from interface.services.runtime_feedback_service import RuntimeFeedbackMixin
from interface.services.git_workflow_service import GitWorkflowMixin
from interface.services.interruption_service import InterruptionMixin

# NEW: Workflow V3 system layer imports
from core.workflow_lock import WorkflowLockManager
from core.project_metadata import ProjectMetadataManager, ProjectMetadata
from core.workflow_settings import WorkflowSettingsManager
from core.timeline_event_store import TimelineEventStore
from core.snapshot_manager import SnapshotManager
from core.ahwi_manager import AHWIManager
from core.timeline_engine import TimelineEngine, TimelineItem
from core.status_manager import StatusManager
from core.checkpoint_projector import CheckpointProjector
from core.git_workflow_manager import GitWorkflowManager
from core.interruption_manager import InterruptionManager

class OrchestratorInterface(
    DiagnosticsMixin, GitHubMixin, TimelineMixin, AHWIMixin, SnapshotMixin,
    WorkflowMixin, ProjectMixin, TeamMixin, AdoptionMixin, DesignSystemMixin,
    UXMixin, LayoutMixin, ThemeMixin, AgentConfigMixin, GovernanceMixin,
    RuntimeFeedbackMixin, GitWorkflowMixin, InterruptionMixin,
):
    """HARD CONTRACT facade v1.0.

    RULES:
    - All public methods return InterfaceResult
    - No method mutates state without explicit contract
    - On any core exception: return CRITICAL error, enter SAFE MODE
    - SAFE MODE blocks all mutating operations until cleared

    Usage:
    from interface.api import OrchestratorInterface
    api = OrchestratorInterface()
    result = api.list_projects_with_status()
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
        self._git_workflow_mgr: Optional[GitWorkflowManager] = None
        self._interruption_mgr: Optional[InterruptionManager] = None

        # Runtime context
        self._active_project_name: Optional[str] = None
        self._active_project = None

        # Review gate (CTO-controlled development gate v3.1.4)
        self._review_mgr = None

        # Safety state
        self._safe_mode: bool = False
        self._last_error: Optional[OrchestratorError] = None

        # Initialize mixin bases (UXMixin, LayoutMixin, ThemeMixin, etc.)
        super().__init__()

    def _init_project_managers(self) -> None:
        """Initialize per-project managers when a project is selected."""
        if not self._active_project:
            return
        gov_dir = self._active_project.ai_governance_path
        self._lock_manager = WorkflowLockManager(gov_dir / "workflow.lock")
        self._event_store = TimelineEventStore(gov_dir)
        self._snapshot_manager = SnapshotManager(gov_dir)
        self._ahwi_manager = AHWIManager(gov_dir)
        from core.review_manager import ReviewManager
        self._review_mgr = ReviewManager(gov_dir, self._event_store)
        # v3.4 managers
        self._init_agent_config()
        from core.workflow_automation_manager import WorkflowAutomationManager
        self._workflow_auto_mgr = WorkflowAutomationManager(gov_dir)
        # v3.6 managers
        self._git_workflow_mgr = GitWorkflowManager(self._active_project.root_path)
        self._interruption_mgr = InterruptionManager(self._active_project.root_path)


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

    # ── Unified State (journal = source of truth, status.md = cache) ──

    def _write_status(self, status) -> None:
        """Persist the checkpoint under the unified-state model.

        The append-only journal (timeline-events.jsonl) is the SOURCE OF TRUTH,
        so we append a CHECKPOINT_SAVED snapshot FIRST, then refresh the status.md
        CACHE. If the cache write fails the journal still holds the truth and the
        cache auto-heals on the next read.
        """
        if self._event_store is not None:
            ctx = status.current_context if status.current_context else {}
            ctx_id = ctx.get("id", "") if isinstance(ctx, dict) else ""
            self._event_store.append(TimelineEvent.create(
                event_type=CheckpointProjector.CHECKPOINT_EVENT_TYPE,
                task_id=ctx_id or "SYSTEM",
                origin="SYSTEM",
                details=CheckpointProjector.build_details(status),
            ))
        StatusManager.write(self._active_project.status_file, status)

    def _project_checkpoint(self):
        """Rebuild the checkpoint Status from the journal, or None if unavailable."""
        if self._event_store is None:
            return None
        return CheckpointProjector.project(self._event_store.read_all())

    def _read_status(self):
        """Read the checkpoint from the status.md cache, auto-healing from the
        journal when the cache is missing or empty."""
        status_file = self._active_project.status_file
        if status_file.exists():
            status = StatusManager.parse(status_file)
            if (status.raw_content or "").strip():
                return status
        # Cache miss → rebuild from the journal (source of truth)
        projected = self._project_checkpoint()
        if projected is not None:
            StatusManager.write(status_file, projected)
            return projected
        return StatusManager.parse(status_file)

    def clear_status_cache(self) -> InterfaceResult:
        """Clear the status.md cache ("vider le cache").

        Deletes the regenerable status.md file. It is rebuilt automatically from
        the journal on the next read (get_checkpoint) or via rebuild_status_cache().
        SCHEMA: () -> InterfaceResult(data: bool)
        """
        if not self._active_project:
            return self._err("NO_PROJECT", "No active project", ErrorSeverity.WARNING)
        try:
            status_file = self._active_project.status_file
            if status_file.exists():
                status_file.unlink()
            return self._ok(True)
        except Exception as e:
            return self._err("CACHE_CLEAR_FAILURE", str(e), ErrorSeverity.WARNING)

    def rebuild_status_cache(self) -> InterfaceResult:
        """Force-rebuild the status.md cache from the journal (source of truth).

        SCHEMA: () -> InterfaceResult(data: bool)
        """
        if not self._active_project:
            return self._err("NO_PROJECT", "No active project", ErrorSeverity.WARNING)
        try:
            projected = self._project_checkpoint()
            if projected is None:
                return self._err(
                    "NO_CHECKPOINT",
                    "No CHECKPOINT_SAVED event found in the journal to rebuild from",
                    ErrorSeverity.WARNING,
                )
            StatusManager.write(self._active_project.status_file, projected)
            return self._ok(True)
        except Exception as e:
            return self._err("CACHE_REBUILD_FAILURE", str(e), ErrorSeverity.WARNING)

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

    # Project discovery, status, PRD, lifecycle, resume & change-request
    # methods now live in interface/services/project_service.py (ProjectMixin).

    # Git remote & GitHub methods (get/set_project_git_remote,
    # get/set_github_credentials, list/create/clone_github_repository) now live in
    # interface/services/github_service.py and are mixed in via GitHubMixin.

    # Prompt, response-submission, workflow-advance & review (approve/reject)
    # methods now live in interface/services/workflow_service.py (WorkflowMixin).

    # Project discovery, status, PRD, lifecycle, resume & change-request
    # methods now live in interface/services/project_service.py (ProjectMixin).

    # Workflow timeline, Ad-Hoc Work Items (AHWI) and Snapshot methods now live
    # in interface/services/{timeline,ahwi,snapshot}_service.py and are mixed in
    # via TimelineMixin, AHWIMixin and SnapshotMixin.

    # Project discovery, status, PRD, lifecycle, resume & change-request
    # methods now live in interface/services/project_service.py (ProjectMixin).

    # Prompt, response-submission, workflow-advance & review (approve/reject)
    # methods now live in interface/services/workflow_service.py (WorkflowMixin).

    # Diagnostics & project-launch methods (_scan_stack, get_start_plan,
    # run_diagnostics) now live in interface/services/diagnostics_service.py
    # and are mixed in via DiagnosticsMixin.
