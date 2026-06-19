# AI Orchestrator — Desktop Application (PySide6)

A native desktop application for the AI Orchestrator system.

## Architecture (3 Layers)

```
┌─────────────────────────────────────────────────────────┐
│  UI LAYER                                               │
│  orchestrator-desktop/                                  │
│  ├── main.py                   # Entry point             │
│  ├── app.py                    # MainWindow (QSS)      │
│  └── widgets/                                           │
│      ├── sidebar.py            # Project list          │
│      ├── status_panel.py       # Editable status       │
│      ├── prd_loader.py         # PRD detection         │
│      ├── prompt_viewer.py      # Prompt display        │
│      ├── response_panel.py     # Response submit       │
│      └── workflow_controls.py  # Advance / Refresh   │
├─────────────────────────────────────────────────────────┤
│  INTERFACE LAYER (SOLE BRIDGE)                         │
│  ├── interface/__init__.py                              │
│  └── interface/api.py          # OrchestratorInterface │
│      # ONLY file allowed to import from core/*         │
├─────────────────────────────────────────────────────────┤
│  SYSTEM LAYER                                           │
│  ai-framework/orchestrator/                             │
│  ├── core/                   # Workflow, Prompt, etc.   │
│  ├── models/                 # Status, Prompt, Project  │
│  ├── storage/                # FileManager            │
│  ├── config/                 # Settings              │
│  └── utils/                  # Logger                  │
└─────────────────────────────────────────────────────────┘
```

## Communication Flow

```
UI Widget ──► Interface API ──► Core Engine ──► status.md
    │              │                │
    │              │                └── SYSTEM LAYER
    │              └── INTERFACE LAYER (sole bridge)
    └── UI LAYER (no core imports allowed)
```

**RULES:**
- UI widgets import **ONLY** from `interface.api`
- `interface/api.py` is the **ONLY** file that imports from `orchestrator/core/*`
- UI **NEVER** reads or writes `status.md` directly
- All file operations go through Interface Layer

## Features

### 1. Project Selector (Sidebar)
- Lists all projects from `Projects/`
- Project selection = runtime context switch
- Visual indicators for valid/invalid projects

### 2. Status Dashboard (Editable)
- **Phase** — editable, writes directly to `status.md`
- **Task** — editable, writes directly to `status.md`
- **Workflow Step** — read-only
- **Validation State** — read-only with color coding
- **Next Action** — shows next prompt reference
- **Active Actor** — Claude / Developer AI selector

### 3. PRD Loader
- Auto-discovers PRD files in `requirements/`:
  - `PRD.md` — main product requirements
  - `PRD-improvement-*.md` — improvement PRDs
  - Any other `.md` files
- **Load Selected PRD** — loads the selected file
- **+ New PRD** — for new projects / major rewrites (resets workflow)
- **+ Improvement PRD** — for feature enhancements (continues workflow)
- **Browse...** — file dialog to add external PRDs

### 4. Prompt Viewer
- Displays rendered prompt from `prompt-catalog.md`
- Clean code-block UI with monospace font
- **Copy Prompt** button (system clipboard)

### 5. Response Panel
- Large text area for AI responses
- **Submit Response** button
- Full validation layer before storage
- Saves to `ai-governance/reports/`
- Updates `status.md` validation state

### 6. Workflow Controls
- **Advance Workflow** — guarded by state machine (green when enabled)
- **Refresh Status** — manual refresh
- Block reason displayed when advance is disabled

### 7. Live File Sync
- **PRIMARY:** `QFileSystemWatcher` watches `status.md` (native OS events)
- **FALLBACK:** `QTimer` at 5 seconds (safety net if watcher misses)
- No dual-source conflict: both trigger the same idempotent `_refresh()`
- UI reflects real-time file changes without caching

## UI Design

- **Dark mode default** (surface-950 background)
- **Linear.app inspired** — clean sidebar, minimal chrome
- **Vercel inspired** — badges, color coding
- **Notion inspired** — card-based layout
- Custom scrollbar styling
- Inter font (falls back to system sans)

## Prerequisites

- Python 3.10+
- PySide6

## Run Instructions

```bash
cd creativity/ai-framework/orchestrator-desktop

# Install dependencies
pip install -r requirements.txt

# Run the desktop app
python main.py
```

## Status.md Integration

The status panel allows editing **Phase** and **Task**:

1. Type new values in the input fields
2. Click **Update Phase** / **Update Task**
3. UI emits signal → **Interface Layer** (`api.update_status`) → **Core Engine** → writes `status.md`
4. UI refreshes to confirm

**Flow:** `UI → Interface API → Core Engine → status.md`

This is useful when:
- The project is not at initial state (like CabinetKines)
- Manual corrections are needed
- Transitioning between major phases

## PRD Discovery Rules

Files in `Projects/{name}/requirements/` are categorized:

| Pattern | Type | Action |
|---------|------|--------|
| `PRD.md` | Main | New project / full rewrite |
| `*improvement*.md` | Improvement | Feature enhancement |
| `*enhancement*.md` | Improvement | Feature enhancement |
| Any other `.md` | Other | Manual classification |

## Interface Layer API

`interface/api.py` exposes these safe methods to the UI:

| Method | Returns | Description |
|--------|---------|-------------|
| `list_projects()` | `List[ProjectDTO]` | Discover all projects |
| `select_project(name)` | `(bool, errors)` | Set active runtime context |
| `get_status()` | `StatusDTO` | Read status.md via core |
| `update_status(phase, task)` | `(bool, msg)` | Write phase/task to status.md |
| `get_next_prompt()` | `PromptDTO` | Get rendered next prompt |
| `submit_response(text)` | `(bool, msg, errors)` | Validate & store response |
| `advance_workflow()` | `(bool, msg)` | Advance if state permits |
| `get_prd_files()` | `List[PrdFileDTO]` | Scan requirements/ |
| `copy_prd_to_requirements(src)` | `(bool, dest)` | Copy external PRD |

## State Machine

The desktop app enforces the same rules as the CLI:

- `prompt-catalog.md` = single workflow authority
- `status.md` = single state truth
- Advance blocked unless `REVIEW_APPROVED` or `VALIDATED`
- No step skipping

## Decoupled Design Benefits

- **Replaceable UI:** Swap PySide6 for Web, CLI, or another framework — Interface Layer stays the same
- **Testable:** Interface Layer can be mocked for UI unit tests
- **Stable Core:** System engine changes don't break UI unless Interface contract changes
- **No leakage:** UI developers never need to know about `orchestrator/core/*`
