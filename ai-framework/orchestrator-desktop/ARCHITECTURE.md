# AI Orchestrator Desktop — Final Architecture v2.0

## 1. Layer Diagram (LOCKED)

```
┌──────────────────────────────────────────────────────────────┐
│ LAYER 1: UI (PySide6)                                        │
│ orchestrator-desktop/                                        │
│ ├── main.py                                                  │
│ └── ui/                                                      │
│     ├── window/      (main_window, title_bar, dialogs)       │
│     ├── pages/       (dashboard, diagnostics)                │
│     ├── components/  (timeline, cards, badges, toast...)     │
│     └── design/      (theme, colors, typography)             │
│                                                              │
│ NOTE: The legacy widgets/ folder (V2 UI) has been removed.   │
│                                                              │
│ RULES:                                                       │
│ • ZERO imports from orchestrator/core/*                      │
│ • ZERO direct file access to status.md                       │
│ • ONLY import: interface.api                                 │
│ • ONLY consume: InterfaceResult, DTO_v1                      │
│ • Error banner displays all failures                         │
└──────────────────────┬───────────────────────────────────────┘
                       │
                       │ InterfaceResult (ok, data, error)
                       │
┌──────────────────────▼───────────────────────────────────────┐
│ LAYER 2: INTERFACE (Hard Contract v1.0)                    │
│ interface/api.py                                             │
│ interface/services/                                          │
│   ├── diagnostics_service.py  (DiagnosticsMixin)             │
│   ├── github_service.py       (GitHubMixin)                  │
│   ├── timeline_service.py     (TimelineMixin)                │
│   ├── ahwi_service.py         (AHWIMixin)                  │
│   ├── snapshot_service.py     (SnapshotMixin)              │
│   ├── workflow_service.py     (WorkflowMixin)              │
│   ├── project_service.py      (ProjectMixin)               │
│   ├── team_service.py         (TeamMixin)     ← v3.1.1       │
│   ├── adoption_service.py     (AdoptionMixin) ← v3.1.2       │
│   ├── design_service.py       (DesignSystemMixin) ← v3.2.2   │
│   ├── ux_service.py           (UXMixin) ← v3.3.1           │
│   ├── layout_service.py       (LayoutMixin) ← v3.3.2       │
│   ├── theme_service.py        (ThemeMixin) ← v3.3.3        │
│   ├── agent_config_service.py  (AgentConfigMixin) ← v3.4.1   │
│   ├── governance_service.py    (GovernanceMixin) ← v3.4.2 / v3.5.1 │
│   ├── git_workflow_service.py  (GitWorkflowMixin) ← v3.6.1 │
│   ├── interruption_service.py  (InterruptionMixin) ← v3.6.2 │
│                                                              │
│ RULES:                                                       │
│ • SOLE file allowed to import orchestrator/core/*            │
│ • EVERY method returns InterfaceResult                       │
│ • EVERY input validated before core call                     │
│ • On core exception: enter SAFE MODE                         │
│ • SAFE MODE blocks all mutations until cleared               │
│ • DTOs are VERSIONED (_v1 suffix, frozen)                    │
│ • No hidden state mutation                                   │
│ • api.py is an aggregator, never a god object                │
└──────────────────────┬───────────────────────────────────────┘
                       │
                       │ Core calls + exception handling
                       │
┌──────────────────────▼───────────────────────────────────────┐
│ LAYER 3: SYSTEM (Orchestrator Engine)                        │
│ ai-framework/orchestrator/                                 │
│ ├── core/                                                    │
│ │   ├── checkpoint_projector.py  (unified state)             │
│ │   ├── team_manager.py          ← v3.1.1                    │
│ │   ├── adoption_manager.py      ← v3.1.2                    │
│ │   ├── review_manager.py        ← v3.1.4 (CTO gate)       │
│ │   ├── design_system_manager.py ← v3.2.2                   │
│ │   ├── audit_manager.py         ← v3.2.4                   │
│ │   ├── ux_config_manager.py     ← v3.3.1                   │
│ │   ├── layout_manager.py        ← v3.3.2                   │
│ │   ├── theme_manager.py         ← v3.3.3                   │
│ │   ├── agent_config_manager.py  ← v3.4.1                   │
│ │   ├── governance_health_manager.py ← v3.4.2               │
│ │   ├── workflow_automation_manager.py ← v3.4.3           │
│ │   ├── governance_compatibility_manager.py ← v3.5.1        │
│ │   ├── git_workflow_manager.py  ← v3.6.1                   │
│ │   ├── interruption_manager.py  ← v3.6.2                   │
│ │   ├── mission_manager.py                                 │
│ │   ├── git_manager.py                                     │
│ │   └── ...                                                │
│ ├── models/                                                  │
│ ├── storage/                                                 │
│ ├── config/                                                  │
│ └── utils/                                                   │
│                                                              │
│ RULES:                                                       │
│ • Never knows UI exists                                      │
│ • Never imports from interface layer                         │
│ • timeline-events.jsonl is single source of truth (append-only)│
│ • status.md is a regenerable cache (mirrors latest CHECKPOINT_SAVED)│
│ • prompt-catalog.md is single workflow authority             │
└──────────────────────────────────────────────────────────────┘
```

## 2. Interface API Contract v1.0

### 2.1 Result Wrapper

```python
@dataclass(frozen=True)
class InterfaceResult:
    ok: bool
    data: Optional[object] = None
    error: Optional[OrchestratorError] = None
```

**Contract:** Every public method MUST return `InterfaceResult`. Never return raw data.

### 2.2 Error Model

```python
class ErrorSeverity(Enum):
    WARNING = "warning"      # User-fixable, UI shows banner
    CRITICAL = "critical"      # System enters SAFE MODE
    FATAL = "fatal"            # Unrecoverable, requires restart

@dataclass(frozen=True)
class OrchestratorError:
    code: str                  # MACHINE-READABLE error code
    message: str               # HUMAN-READABLE description
    severity: ErrorSeverity    # Classification
    details: list[str]         # Additional context
```

### 2.3 DTO Definitions v1.0 (FROZEN)

```python
@dataclass(frozen=True)
class ProjectDTO_v1:
    name: str
    path: str
    valid: bool
    prd_exists: bool

@dataclass(frozen=True)
class StatusDTO_v1:
    phase: str
    task: str
    workflow_step: str
    validation_state: str
    can_advance: bool
    next_prompt: str

@dataclass(frozen=True)
class PromptDTO_v1:
    id: str
    title: str
    raw_template: str
    rendered: str

@dataclass(frozen=True)
class PrdFileDTO_v1:
    name: str
    path: str
    category: str   # MAIN | IMPROVEMENT | OTHER
    size: int
```

**Versioning Rule:** v1.0 fields are LOCKED. Future changes require new version (v2).

### 2.4 Method Signatures

| Method | Input Schema | Output Schema | Safe Mode Gate |
|--------|-------------|---------------|----------------|
| `list_projects()` | `()` | `InterfaceResult(data: List[ProjectDTO_v1])` | NO |
| `select_project(name: str)` | `name: str, max 256 chars` | `InterfaceResult(data: bool)` | YES |
| `get_status()` | `()` | `InterfaceResult(data: StatusDTO_v1 \| None)` | NO |
| `update_status(phase, task)` | `phase: str, task: str, max 512 chars each` | `InterfaceResult(data: str)` | YES |
| `get_next_prompt()` | `()` | `InterfaceResult(data: PromptDTO_v1 \| None)` | NO |
| `copy_prompt()` | `()` | `InterfaceResult(data: bool)` | NO |
| `submit_response(text)` | `text: str, max 500_000 chars` | `InterfaceResult(data: str)` | YES |
| `advance_workflow()` | `()` | `InterfaceResult(data: str)` | YES |
| `get_prd_files()` | `()` | `InterfaceResult(data: List[PrdFileDTO_v1])` | NO |
| `copy_prd_to_requirements(src)` | `src: str, max 4096 chars` | `InterfaceResult(data: str)` | YES |
| `generate_team_documents()` | `()` | `InterfaceResult(data: dict)` | YES |
| `get_team_profile(role)` | `role: str, max 64 chars` | `InterfaceResult(data: dict\|None)` | NO |
| `adopt_existing_project(...)` | `source, name, from_github` | `InterfaceResult(data: dict)` | YES |
| `get_adoption_status()` | `()` | `InterfaceResult(data: dict)` | NO |
| `push_changes()` | `()` | `InterfaceResult(data: bool)` | YES |
| `get_last_commit_info()` | `()` | `InterfaceResult(data: dict)` | NO |
| `approve_task()` | `()` | `InterfaceResult(data: bool)` | YES |
| `reject_task(checklist)` | `checklist: dict` | `InterfaceResult(data: bool)` | YES |
| `regenerate_mission_dossier(task_id)` | `task_id: str, max 64 chars` | `InterfaceResult(data: str)` | YES |
| `create_design_registry()` | `()` | `InterfaceResult(data: str)` | YES |
| `get_design_token(token_name)` | `token_name: str, max 64 chars` | `InterfaceResult(data: dict\|None)` | NO |
| `is_ui_task(task_id)` | `task_id: str, max 64 chars` | `InterfaceResult(data: bool)` | NO |
| `get_task_details(task_id)` | `task_id: str, max 64 chars` | `InterfaceResult(data: dict\|None)` | NO |
| `get_task_audit(task_id)` | `task_id: str, max 64 chars` | `InterfaceResult(data: dict)` | NO |
| `get_shortcuts()` | `()` | `InterfaceResult(data: dict)` | NO |
| `set_shortcut(action, shortcut)` | `action: str, shortcut: str` | `InterfaceResult(data: bool)` | YES |
| `trigger_undo()` | `()` | `InterfaceResult(data: bool)` | YES |
| `trigger_redo()` | `()` | `InterfaceResult(data: bool)` | YES |
| `mark_onboarding_seen()` | `()` | `InterfaceResult(data: bool)` | YES |
| `get_glossary_tooltip(term)` | `term: str, max 128 chars` | `InterfaceResult(data: str\|None)` | NO |
| `save_layout(config)` | `config: dict` | `InterfaceResult(data: bool)` | YES |
| `restore_layout()` | `()` | `InterfaceResult(data: dict\|None)` | NO |
| `get_responsive_breakpoints()` | `()` | `InterfaceResult(data: dict)` | NO |
| `get_theme()` | `()` | `InterfaceResult(data: dict)` | NO |
| `set_theme(mode)` | `mode: str, max 16 chars` | `InterfaceResult(data: str)` | YES |
| `get_icon(icon_name)` | `icon_name: str, max 64 chars` | `InterfaceResult(data: str\|None)` | NO |
| `get_animation_enabled()` | `()` | `InterfaceResult(data: bool)` | NO |
| `set_animation_enabled(enabled)` | `enabled: bool` | `InterfaceResult(data: bool)` | YES |
| `detect_system_theme()` | `()` | `InterfaceResult(data: str)` | NO |

## 3. Error Propagation Model

### 3.1 Core Failure

```
Core Exception
     │
     ▼
Interface Layer catches
     │
     ▼
_enter_safe_mode(OrchestratorError(
    code="CORE_FAILURE",
    severity=CRITICAL,
    details=traceback[-3:]
))
     │
     ▼
Returns InterfaceResult(ok=False, error=...)
     │
     ▼
UI displays error_banner with [CODE] message
     │
     ▼
All mutating actions BLOCKED until safe mode cleared
```

### 3.2 status.md Corruption

```
StatusManager.parse() raises
     │
     ▼
Interface Layer catches
     │
     ▼
_enter_safe_mode(OrchestratorError(
    code="STATUS_CORRUPT",
    severity=CRITICAL,
    details=[...]
))
     │
     ▼
UI shows: "STATUS_CORRUPT: status.md unreadable"
     │
     ▼
System enters RECOVERY STATE
User must manually fix status.md, then clear safe mode
```

### 3.3 Interface Failure

```
Interface method error (input validation, etc.)
     │
     ▼
Returns InterfaceResult(ok=False, error=...)
     │
     ▼
UI displays error_banner
     │
     ▼
UI blocks the specific action (button stays enabled for retry)
```

### 3.4 UI Exception

```
Widget code raises
     │
     ▼
Caught in _refresh() or slot handler
     │
     ▼
error_banner shows: "UI_EXCEPTION: ..."
     │
     ▼
System does NOT enter safe mode (UI bug, not core failure)
```

## 4. File Watcher Safety

### PRIMARY: QFileSystemWatcher

- Watches `status.md` via OS-native file change events
- On change: triggers `_refresh()` immediately
- Re-adds path after rewrite (handles file replacement)

### FALLBACK: QTimer (5s)

- **NEVER auto-refreshes state**
- **ONLY shows warning banner:**
  ```
  [SYNC_WARNING] File watcher may have missed changes.
                 Click Refresh to sync.
  ```
- Banner dismissed on:
  - Manual Refresh button click
  - QFileSystemWatcher event (primary working)

**Why:** Silent auto-sync can overwrite user intent. Explicit manual refresh is the only safe state mutation.

## 5. System Safety Rules

| # | Rule | Enforcement |
|---|------|-------------|
| 1 | No unversioned DTOs | `grep -r "class .*DTO:"` must show `_v1` |
| 2 | No raw returns | Every method returns `InterfaceResult` |
| 3 | No silent failures | Every error has code + message + severity |
| 4 | No hidden mutation | All state changes go through Interface |
| 5 | No direct file access | UI never touches `status.md` |
| 6 | No auto-sync fallback | Timer only warns, never refreshes |
| 7 | Safe mode on critical | Core failures block all mutations |
| 8 | Full traceability | Every error carries `details` |
| 9 | Deterministic behavior | Same input → same InterfaceResult |
| 10 | Replaceable UI | UI can be swapped without touching Interface or Core |

## 6. Determinism Guarantees

1. `prompt-catalog.md` = single workflow authority (read-only by system)
2. `timeline-events.jsonl` = single source of truth (append-only journal)
3. `status.md` = regenerable cache (write through Interface, auto-heals from journal)
4. Interface methods are idempotent where possible
5. No global mutable state in UI layer
6. Safe mode is monotonic: once entered, stays until explicit clear

## 7. Communication Flow (Final)

```
User Action
     │
     ▼
UI Widget ──► Interface API ──► Core Engine ──► status.md
     │              │                │
     │              │                └── SYSTEM LAYER (orchestrator/)
     │              └── INTERFACE LAYER (interface/api.py)
     └── UI LAYER (widgets/*.py)

Error Path:
     │
     ▼
Core Exception ──► Interface catch ──► SAFE MODE
                                              │
                                              ▼
                                         InterfaceResult(ok=False)
                                              │
                                              ▼
                                         UI error_banner
                                              │
                                              ▼
                                         Mutations BLOCKED
```

---

**Architecture Status: LOCKED v2.0**

No layer may bypass the Interface. No DTO may be unversioned. No error may be silent.

---

## Appendix B: Governance File Conventions (v3.3.4)

### B.1 Role-Based Rules Injection (Option C)

Since v3.3.4, the Orchestrator supports **role-specific governance files** to prevent rule pollution across agent profiles.

**Convention:**
- ``rules/rules.md`` — Common rules (injected for ALL tasks)
- ``rules/rules.{role}.md`` — Role-specific rules (injected ONLY when role matches)
- ``skills/skills.md`` — Common skills (injected for ALL tasks)
- ``skills/skills.{role}.md`` — Role-specific skills (injected ONLY when role matches)

**Supported roles:** `backend`, `frontend`, `mobile`, `devops`, `architect`, `qa`

**Role Detection Priority (MissionManager):**
1. ``assignments.md`` table → `Task ID` → `Primary Profile` column
2. Task tags from ``phases.md`` (`backend`, `frontend`, `mobile`, `ui`→frontend, `api`→backend)

**Fallback:**
- If ``rules.{role}.md`` is missing (legacy project pre-v3.3.4), MissionManager falls back to ``rules.md`` only and logs a warning.

**Project Creation (ProjectMixin.create_project):**
- Parses ``developer-rules-template.md`` sections 1-5 → ``rules.md``
- Extracts section 6 examples → ``rules.{role}.md``
- Generates ``skills.{role}.md`` from ``TeamProfile.expertise``
- Mobile files created ONLY if project description contains mobile keywords.

---

## Appendix: Workflow V3 (Dynamic Timeline)

### A.1 New Data Model

Workflow V3 introduces a dynamic timeline built from three sources:

1. **Immutable baseline**: `phases.md` (planned phases and tasks)
2. **Dynamic ad-hoc work**: `ai-governance/ad-hoc/*.md` (AHWI files)
3. **Event history**: `ai-governance/timeline-events.jsonl` (append-only log)

The **lightweight checkpoint** in `status.md` stores only:
- `phase` and `workflow_step`
- `current_context` (type + id) — the resume target
- `validation_state`
- `next_action` prompt

### A.2 New Files

| File | Purpose |
|------|---------|
| `project-metadata.yaml` | Project identity, agents, workflow version |
| `ai-governance/workflow.lock` | Prevents concurrent mutation (auto-expiry) |
| `ai-governance/timeline-events.jsonl` | Append-only event log |
| `ai-governance/ad-hoc/` | AHWI markdown files |
| `ai-governance/snapshots/` | Governance snapshots for rollback |
| `ai-framework/config/workflow.yaml` | Max nested depth, priorities, snapshot retention |

### A.3 Transaction Pattern

Every mutating operation follows this sequence:
1. Acquire `workflow.lock`
2. Create snapshot (before risky changes)
3. Append timeline event
4. Update `status.md` checkpoint
5. Release `workflow.lock`

### A.4 New DTOs (v1)

```python
@dataclass(frozen=True)
class AdHocTaskDTO_v1:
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
    id: str
    type: str        # PHASE | PLANNED_TASK | AD_HOC_TASK
    name: str
    status: str      # PENDING | IN_PROGRESS | CURRENT | COMPLETED | ...
    priority: str
    origin: str       # PLANNED | AD_HOC
    creator: str
    parent_id: str
    linked_task: str
    is_nested: bool

@dataclass(frozen=True)
class SnapshotDTO_v1:
    id: str
    timestamp: str
    trigger: str

@dataclass(frozen=True)
class ResumeContextDTO_v1:
    project_name: str
    current_context_type: str
    current_context_id: str
    next_action: str
    pending_agent: str
    last_checkpoint: str
    active_adhoc_count: int

@dataclass(frozen=True)
class AgentConfigDTO_v1:
    version: str
    agents: dict
    behavior: dict
    models: dict

@dataclass(frozen=True)
class GovernanceHealthDTO_v1:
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
    name: str
    node_type: str
    status: str
    agents: tuple

@dataclass(frozen=True)
class DependencyEdgeDTO_v1:
    source: str
    target: str
    edge_type: str
    shared: tuple

@dataclass(frozen=True)
class GovernanceCompatibilityReportDTO_v1:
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
    project_name: str
    gcs: int
    badge: str
    missing_count: int
    migration_needed: bool
    schema_version_current: str
    schema_version_target: str


@dataclass(frozen=True)
class TaskInterruptionDTO_v1:
    task_id: str
    branch_name: str
    last_commit_hash: str
    last_commit_message: str
    modified_files_count: int


@dataclass(frozen=True)
class ValidationResultDTO_v1:
    valid: bool
    tests_passed: bool
    gcs_score: int
    no_placeholders: bool
    errors: tuple = ()
```

### A.5 New Interface Methods

| Method | Input | Output | Lock |
|--------|-------|--------|------|
| `get_workflow_timeline()` | `()` | `List[TimelineItemDTO_v1]` | NO |
| `create_ad_hoc_task(...)` | creator, reason, impact, priority, linked_task, parent_context | `AdHocTaskDTO_v1` | YES |
| `complete_ad_hoc_task(id, resolution)` | ahwi_id, resolution | `ResumeContextDTO_v1` | YES |
| `cancel_ad_hoc_task(id, reason)` | ahwi_id, cancel_reason | `None` | NO |
| `get_ad_hoc_tasks()` | `()` | `List[AdHocTaskDTO_v1]` | NO |
| `create_snapshot(trigger)` | trigger_reason | `SnapshotDTO_v1` | YES |
| `restore_snapshot(id)` | snapshot_id | `None` | NO |
| `list_snapshots()` | `()` | `List[SnapshotDTO_v1]` | NO |
| `resume_project(name)` | project_name | `ResumeContextDTO_v1` | NO |
| `get_agent_config()` | `()` | `AgentConfigDTO_v1` | NO |
| `update_agent_config(updates)` | updates: dict | `bool` | YES |
| `get_model_for_role(role)` | role: str | `str` | NO |
| `get_health_dashboard()` | `()` | `List[GovernanceHealthDTO_v1]` | NO |
| `get_drift_warnings(project_name)` | project_name: str | `List[str]` | NO |
| `get_dependency_graph()` | `()` | `dict(nodes, edges)` | NO |
| `check_auto_advance(task_id)` | task_id: str | `bool` | NO |
| `suggest_parallel_tasks()` | `()` | `List[str]` | NO |
| `get_task_risk_level(task_id)` | task_id: str | `str` | NO |
| `check_recovery_needed()` | `()` | `List[dict]` | NO |
| `check_governance_compatibility(project_name)` | project_name | `GovernanceCompatibilityReportDTO_v1` | NO |
| `propose_migration(project_name)` | project_name | `dict` | NO |
| `execute_migration(project_name, rules_tag, dry_run)` | project_name, rules_tag, dry_run | `str` | YES |
| `commit_migration(project_name, rules_tag)` | project_name, rules_tag | `bool` | YES |
| `list_migrations(project_name)` | project_name | `List[dict]` | NO |
| `create_task_branch(task_id)` | task_id | `str` | YES |
| `commit_file(task_id, path, message)` | task_id, path, message | `str` | YES |
| `push_and_request_review(task_id)` | task_id | `bool` | YES |
| `merge_task_branch(task_id)` | task_id | `bool` | YES |
| `abort_task_branch(task_id)` | task_id | `bool` | YES |
| `detect_interrupted_tasks()` | `()` | `List[TaskInterruptionDTO_v1]` | NO |
| `resume_task(task_id)` | task_id | `bool` | YES |
| `rollback_task(task_id)` | task_id | `bool` | YES |
| `get_active_branch()` | `()` | `str` | NO |
| `get_all_branches()` | `()` | `List[str]` | NO |

### A.6 Resume Logic

When an AHWI completes or cancels, the system determines the resume target:
1. **parent_context** if present (nested AHWI)
2. **linked_task** if present
3. **IDLE** as fallback

The `resume_project()` API returns the full welcome-back context including active AHWI count and pending agent.
