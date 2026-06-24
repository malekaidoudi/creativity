# AI Orchestrator — System Architecture

## Layer Separation (ABSOLUTE RULE)

This system has TWO strictly separated layers. They must NEVER mix.

---

## Layer 1: SYSTEM (ai-framework/)

**Path:** `creativity/ai-framework/`

**Role:** AI Operating System — the orchestrator engine

**Contains:**
- `orchestrator/` — workflow engine, prompt engine, validation, CLI
- `templates/` — prompt-catalog.md (single source of truth)
- `claude/` — agent rules and skills

**Responsibilities:**
- Execute prompt-catalog workflows
- Validate AI responses
- Manage state transitions
- Provide CLI for human-in-the-loop
- Govern projects but NEVER contain them

**What it is NOT:**
- NOT a project
- NOT a product
- NOT an application
- DOES NOT contain business logic

---

## Layer 2: PRODUCT (Projects/)

**Path:** `creativity/Projects/{project-name}/`

**Role:** Isolated SaaS product instances

**Each project is:**
- Completely independent
- Its own future GitHub repo
- Governed by the orchestrator but NOT part of it

**Contains per project:**
- `requirements/` — PRD, specs
- `ai-governance/` — status.md, reports, architecture docs
- Application code (future)

**Examples:**
- `Projects/CabinetKines/` — kinesitherapy SaaS
- `Projects/ProjectX/` — future project

---

## Interaction Rules

```
┌─────────────────────────────────────┐
│  SYSTEM LAYER: ai-framework/        │
│  • Orchestrator engine               │
│  • prompt-catalog.md                 │
│  • validation & workflow logic       │
└──────────────┬──────────────────────┘
               │ reads/writes
               │ governance files
               ▼
┌─────────────────────────────────────┐
│  PRODUCT LAYER: Projects/*/          │
│  • PRD, requirements/                │
│  • ai-governance/status.md           │
│  • ai-governance/reports/            │
│  • Application code (future repo)   │
└─────────────────────────────────────┘
```

### RULES

1. **Orchestrator NEVER stores project code**
2. **Projects NEVER contain orchestrator logic**
3. **Shared surface:** only governance files (status.md, reports)
4. **No shared logic** except governance rules enforced by system
5. **Project selection** is runtime context only

---

## Module Map

### System Modules (ai-framework/orchestrator/)

| Module | Role |
|--------|------|
| `core/prompt_engine.py` | Load prompt-catalog.md, enforce transitions |
| `core/validation_engine.py` | Validate AI responses before storage |
| `core/workflow_engine.py` | State machine, control execution flow |
| `core/project_loader.py` | Discover projects in `Projects/` (external) |
| `core/status_manager.py` | Read/write project `status.md` (external) |
| `core/clipboard_manager.py` | Cross-platform clipboard |
| `config/settings.py` | Fixed paths: `Projects/`, `ai-framework/` |

### Product Files (Projects/{name}/)

| File | Role |
|------|------|
| `requirements/PRD.md` | Product requirements |
| `ai-governance/timeline-events.jsonl` | Append-only event journal (single source of truth) |
| `ai-governance/status.md` | Workflow checkpoint cache (regenerated from the journal) |
| `ai-governance/reports/*.md` | Stored AI responses |

---

## State Machine (Workflow)

```
PRD → PROMPT-000 → PROMPT-001 → PROMPT-002 → PROMPT-003 → PROMPT-004 → PROMPT-005

CHANGE FLOW:
PROMPT-100 → PROMPT-101
```

Every transition is validated by `WorkflowEngine` against `VALID_TRANSITIONS`.
Advance is blocked unless `validation_state` is `REVIEW_APPROVED` or `VALIDATED`.

---

## Determinism Guarantees

- `prompt-catalog.md` = single authority for workflow
- `status.md` = single source of truth for state
- `Projects/` path = fixed, no override
- No hidden logic, no implicit behavior, no silent overrides
