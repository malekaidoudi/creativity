# AI Orchestrator Desktop — Final Architecture v2.0

## 1. Layer Diagram (LOCKED)

```
┌──────────────────────────────────────────────────────────────┐
│ LAYER 1: UI (PySide6)                                        │
│ orchestrator-desktop/                                        │
│ ├── main.py                                                  │
│ ├── app.py                                                   │
│ └── widgets/                                                 │
│     ├── sidebar.py                                           │
│     ├── status_panel.py                                      │
│     ├── prompt_viewer.py                                     │
│     ├── response_panel.py                                    │
│     ├── prd_loader.py                                        │
│     └── workflow_controls.py                                 │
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
│                                                              │
│ RULES:                                                       │
│ • SOLE file allowed to import orchestrator/core/*            │
│ • EVERY method returns InterfaceResult                       │
│ • EVERY input validated before core call                     │
│ • On core exception: enter SAFE MODE                         │
│ • SAFE MODE blocks all mutations until cleared               │
│ • DTOs are VERSIONED (_v1 suffix, frozen)                    │
│ • No hidden state mutation                                   │
└──────────────────────┬───────────────────────────────────────┘
                       │
                       │ Core calls + exception handling
                       │
┌──────────────────────▼───────────────────────────────────────┐
│ LAYER 3: SYSTEM (Orchestrator Engine)                        │
│ ai-framework/orchestrator/                                 │
│ ├── core/                                                    │
│ ├── models/                                                  │
│ ├── storage/                                                 │
│ ├── config/                                                  │
│ └── utils/                                                   │
│                                                              │
│ RULES:                                                       │
│ • Never knows UI exists                                      │
│ • Never imports from interface layer                         │
│ • status.md is single source of truth                        │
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
2. `status.md` = single state truth (write ONLY through Interface)
3. Interface methods are idempotent where possible
4. No global mutable state in UI layer
5. Safe mode is monotonic: once entered, stays until explicit clear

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

### A.6 Resume Logic

When an AHWI completes or cancels, the system determines the resume target:
1. **parent_context** if present (nested AHWI)
2. **linked_task** if present
3. **IDLE** as fallback

The `resume_project()` API returns the full welcome-back context including active AHWI count and pending agent.
