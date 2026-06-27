"""Versioned Data Transfer Objects (DTOs) exposed by the interface layer.

These live in their own module (instead of inside api.py) so that both the
OrchestratorInterface facade AND the per-domain service mixins can import them
without creating a circular import.

VERSIONED — never change field names of existing _v1 DTOs.
LAYER: INTERFACE LAYER
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ProjectDTO_v1:
    """v1.0 — Project metadata exposed to UI."""
    name: str
    path: str
    valid: bool
    prd_exists: bool
    gcs: int = 0  # v3.5.3 — Governance Compatibility Score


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
    gcs: int = 0  # v3.5.3 — Governance Compatibility Score
    migration_needed: bool = False  # v3.5.3
    schema_version_current: str = ""  # v3.5.3
    schema_version_target: str = ""  # v3.5.3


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
    custom_prompt: str = ""


@dataclass(frozen=True)
class TimelineItemDTO_v1:
    """v1.1 — Unified timeline entry (planned or ad-hoc)."""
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
    tags: list[str] = field(default_factory=list)
    assigned_profile: str = ""
    assigned_service: str = ""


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


@dataclass(frozen=True)
class AgentConfigDTO_v1:
    """v1.0 — Agent configuration snapshot."""
    version: str
    agents: dict
    behavior: dict
    models: dict


@dataclass(frozen=True)
class GovernanceHealthDTO_v1:
    """v1.0 — Project health scorecard."""
    name: str
    path: str
    overall_score: float
    rejection_risk: float
    ahwi_count: int
    technical_debt_score: float
    drift_detected: bool
    drift_details: tuple
    last_activity: str
    governance_complete: bool


@dataclass(frozen=True)
class DependencyNodeDTO_v1:
    """v1.0 — Node in the cross-project dependency graph."""
    name: str
    node_type: str
    status: str
    agents: tuple


@dataclass(frozen=True)
class DependencyEdgeDTO_v1:
    """v1.0 — Edge in the cross-project dependency graph."""
    source: str
    target: str
    edge_type: str
    shared: tuple


@dataclass(frozen=True)
class RuntimeFeedbackDTO_v1:
    """v1.0 — Runtime error feedback with auto-classification and routing."""
    feedback_id: str
    task_id: str
    severity: str              # INFO | WARNING | ERROR | CRITICAL
    category: str              # COMPILATION | RUNTIME | LOGIC | UI | ARCHITECTURE | PERFORMANCE | SECURITY
    error_type: str            # e.g. NullReferenceException
    stacktrace: str
    observed: str
    expected: str
    reproduction: str
    screenshots: tuple         # paths
    auto_assigned: bool
    assigned_role: str          # developer | cto
    status: str                # OPEN | IN_PROGRESS | RESOLVED | ESCALATED | CLOSED
    created_at: str
    resolved_at: str = ""
    ahwi_id: str = ""


@dataclass(frozen=True)
class GovernanceCompatibilityReportDTO_v1:
    """v1.0 — Full governance compatibility report."""
    drift_score: int
    gcs: int
    schema_version_current: str
    schema_version_target: str
    missing_files: tuple
    outdated_files: tuple
    compatible: bool
    migration_needed: bool
    rules_tag: str
    format_drift_count: int
    version_gap: int


@dataclass(frozen=True)
class GovernanceScoreDTO_v1:
    """v1.0 — Lightweight governance score for UI."""
    project_name: str
    gcs: int
    badge: str
    missing_count: int
    migration_needed: bool
    schema_version_current: str
    schema_version_target: str


@dataclass(frozen=True)
class TaskInterruptionDTO_v1:
    """v1.0 — Details of an interrupted task for recovery UI."""
    task_id: str
    branch_name: str
    last_commit_hash: str
    last_commit_message: str
    modified_files_count: int


@dataclass(frozen=True)
class ValidationResultDTO_v1:
    """v1.0 — Pre-merge validation gate result."""
    valid: bool
    tests_passed: bool
    gcs_score: int
    no_placeholders: bool
    errors: tuple = ()

