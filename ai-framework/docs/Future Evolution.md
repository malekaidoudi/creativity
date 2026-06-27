# AI Orchestrator Desktop — Future Evolution Roadmap

## Primary Objective

Maintain a reliable, traceable, scalable, and architecturally disciplined AI orchestration platform.

Every future feature must reinforce this objective. No feature may compromise determinism, traceability, or project isolation.

---

## Legend

| Priority | Meaning |
|:---|:---|
| **CRITICAL** | Blocks commercial viability or breaks core workflow guarantees. Must ship in next minor version. |
| **HIGH** | Significantly improves user trust, workflow quality, or platform robustness. |
| **MEDIUM** | Adds competitive differentiation and developer productivity. |
| **LOW** | Nice-to-have enhancements and experimental capabilities. |

---

## Version 3.1 — Foundation & Project Adoption

**Theme:** Close the gap between "greenfield-only" and "real-world projects."

**Release Target:** Next minor release after current v3.XX stable.

### 3.1.1 Enhanced PROMPT-000 — Team Architecture & Versioned Initialization

**Priority:** CRITICAL  
**Scope:** `ai-framework/templates/prompt-catalog.md`

The current PROMPT-000 only generates 7 governance files. It must now also produce:

1. **Team Architecture Document** (`.ai-governance/team.md`)
   * Define precise developer profiles required for the project.
   * For each profile, detail:
     * **Rules & Responsibilities:** scope of action, deliverables, decision boundaries.
     * **Skills & Competencies:** languages, frameworks, tools, and domain expertise.
   * Examples of profiles: Frontend Developer, Backend Developer, Mobile Developer, DevOps Engineer, UI/UX Designer, Security Engineer, Database Architect.

2. **Task-to-Profile Assignment Matrix** (embedded in `phases.md` or standalone `.ai-governance/assignments.md`)
   * Every task in `phases.md` must explicitly declare:
     * **Assigned Profile:** which developer profile owns the task.
     * **Required Skills:** subset of skills from the profile needed for this specific task.
     * **Estimated Effort:** in hours, relative to profile seniority.

3. **Version Planning & Marketability Gate** (embedded in `phases.md`)
   * The roadmap must define explicit version targets.
   * **Version 1.0** must be a **complete, marketable product** — not a prototype.
   * Each phase and task must be tagged with a target version (e.g., `v1.0`, `v1.1`, `v2.0`).
   * A "Marketability Checklist" must be included defining minimum criteria for v1.0 (feature completeness, security baseline, performance budgets, documentation, deployment readiness).

**Acceptance Criteria:**
- `PROMPT-000` generates all 7 legacy files PLUS `team.md` and `assignments.md`.
- `phases.md` contains version tags on every phase.
- The CTO can justify v1.0 scope to a non-technical stakeholder.

---

### 3.1.2 PROMPT-006 — Existing Project Onboarding & Adoption Flow

**Priority:** CRITICAL  
**Scope:** `ai-framework/templates/prompt-catalog.md` + orchestrator engine

The system must offer an alternative entry point for projects that are **already in progress**.

**Trigger:** User selects "Adopt Existing Project" instead of "New Project from PRD."

**Activation & Routing Logic**

The `workflow_engine.py` must implement explicit routing logic to choose between `PROMPT-000` (new project) and `PROMPT-006` (adopted project):

```
IF project_creation_mode == "NEW_FROM_PRD":
    → workflow_step = "PROMPT-000"
    → phase = "INITIALIZATION"

ELIF project_creation_mode == "ADOPT_EXISTING":
    → workflow_step = "PROMPT-006"
    → phase = "ADOPTION"
    → status.md initializes with:
        - type: ADOPTED_TASK
        - id: PROJECT_ONBOARDING
```

The orchestrator UI must expose two distinct entry points:
1. **"New Project"** → launches `PROMPT-000` (requires PRD file path).
2. **"Adopt Existing Project"** → launches `PROMPT-006` (requires local path or GitHub URL).

The `ProjectMetadataManager` must store `creation_mode: "ADOPTED"` so that subsequent workflow restarts correctly reload `PROMPT-006` context instead of defaulting to `PROMPT-000`.

**Inputs:**
- Path to an existing local project folder (inside or outside `Projects/`).
- Optional: GitHub repository URL.
- Optional: Flag indicating the project is a **mobile application** that depends on a **web application** already managed inside `Projects/`.

**CTO Agent Workflow (PROMPT-006):**

1. **Discovery & Ingestion**
   * If a GitHub URL is provided: clone into `Projects/{project-name}/`.
   * If a local path is provided: validate structure and copy/reference into `Projects/`.

2. **Functional Logic Extraction**
   * Read existing source code, configuration files, and documentation.
   * Reconstruct the **product vision** and **business logic** from code, not from a PRD.
   * Generate a "Reverse-Engineered PRD" saved to `requirements/PRD-ADOPTED.md`.

3. **Architecture Reconciliation**
   * Map the existing codebase to the orchestrator's governance model.
   * Produce:
     * `architecture.md` (current-state diagram).
     * `decisions.md` (ADRs inferred from the code).
     * `rules.md` and `skills.md` (adapted to detected stack).
   * Identify violations of the orchestrator's architectural standards and flag them as `TECHNICAL-DEBT-{id}`.

4. **Mobile-Dependency Handling**
   * If the adopted project is a mobile app with a dependent web backend already in `Projects/`:
     * Link the two projects via `project-metadata.yaml` cross-reference.
     * Ensure shared contracts (API schemas, types) are synchronized.
     * The CTO must validate that changes to the web app do not break the mobile app during the workflow.

5. **Governance Bootstrap**
   * Generate `status.md`, `phases.md`, and all governance files as if this were a new project, but with **adopted** state.
   * The first phase is always `PHASE 0: Stabilization & Debt Reduction` before any new feature work.

**Deliverable:** Integration Audit Report (`.ai-governance/reports/adoption-audit.md`)

**Contents:**
- Project summary & detected stack.
- Current architecture diagram.
- Existing features inventory.
- Strengths & weaknesses.
- Technical debt list with severity.
- Recommended corrections.
- Suggested initial roadmap (PHASE 0 → standard phases).

**Acceptance Criteria:**
- A user can point the orchestrator at any GitHub repo and receive a fully governed project within the `Projects/` structure.
- Mobile-to-web dependencies are explicitly declared and protected.
- `PROMPT-006` exists in `prompt-catalog.md` with the same level of detail as `PROMPT-000`.

---

### 3.1.3 GitHub Repository Management

**Priority:** CRITICAL  
**Scope:** `orchestrator/core/` + UI layer

**Capabilities:**
- Authenticate with GitHub (OAuth device flow or PAT).
- List accessible repositories.
- Clone existing repositories into `Projects/`.
- Create new repositories for new projects.
- Create feature branches per task (`feature/TASK-{id}`).
- Commit validated changes with structured messages.
- Push to remote.
- Open Pull Requests with auto-generated descriptions based on the development report.

**Governance Rules:**
- `ai-governance/` and `requirements/` must NEVER be committed to the application repository.
- The orchestrator must auto-generate a `.gitignore` at project creation that excludes governance directories.
- Git history is the **source of code truth**; the orchestrator is the **source of workflow truth**.

**Acceptance Criteria:**
- `GitManager` class exists in `orchestrator/core/`.
- UI exposes "Connect GitHub" and "Push Changes" buttons.
- No governance file ever leaks into the application repo.

---

### 3.1.4 CTO-Controlled Development Gate Before Task Completion

**Priority:** CRITICAL  
**Scope:** `orchestrator/core/workflow_engine.py` + UI

A task is **not** DONE until the CTO validates implementation, tests, documentation, and repository state.

**New Workflow:**
1. Developer Agent implements task and produces a development report.
2. CTO Agent reviews:
   - Architecture compliance.
   - Code quality & rule adherence.
   - Test coverage.
   - Documentation completeness.
   - Git diff sanity.
3. On validation, CTO chooses:
   - **Option A — Direct Repository Update:** CTO triggers commit, merge, and push.
   - **Option B — Request Developer Action:** CTO issues a correction mission; workflow returns to development.

**UI Requirements:**
- "Approve" and "Reject" buttons in the task review panel.
- Rejection must include a structured correction checklist.

**Acceptance Criteria:**
- No task can transition to the next prompt without `Validation State = REVIEW_APPROVED`.
- Manual editing of `status.md` is no longer required to advance workflow.

---

## Version 3.2 — Workflow Validation & Transparency

**Theme:** Make the workflow observable, accountable, and design-aware.

### 3.2.1 Automated Mission Dossier Compilation

**Priority:** HIGH  
**Scope:** `orchestrator/core/`

Before any task is assigned to a Developer Agent, the system must compile a **Mission Dossier** (`.ai-governance/missions/mission-{task_id}.md`).

**Contents:**
- Task objectives and acceptance criteria (from `phases.md`).
- Applicable rules from `.ai-governance/rules/rules.md`.
- Required skills from `.ai-governance/skills/skills.md`.
- Architecture constraints from `architecture.md`.
- Design system references (if UI task).
- Git branch name and expected files to modify.

**Acceptance Criteria:**
- The Developer Agent receives a unified markdown file, not a raw prompt string.
- The dossier is regenerated if rules, skills, or architecture change.

---

### 3.2.2 Design Governance & Design System Approval

**Priority:** HIGH  
**Scope:** UI layer + governance files

**Problem:** AI-generated applications often become visually inconsistent.

**Solution:**
- The first UI task in every project triggers a **Design Review Milestone**.
- Developer Agent provides screenshots, component previews, color palette, typography, spacing examples.
- User performs Design Approval (approve, request changes, or select between alternatives).
- Once approved, the system creates a permanent **Design System Registry** (`.ai-governance/design-system.md`) containing:
  - Color system (hex, semantic tokens).
  - Typography rules (font families, scales, weights).
  - Button styles (variants, states, sizes).
  - Input styles (focus, error, disabled).
  - Card styles (padding, shadows, borders).
  - Navigation styles.
  - Icon set reference.
  - Spacing rules (grid, gutters, margins).
  - Animation principles (duration, easing, allowed transforms).

**Acceptance Criteria:**
- All future UI tasks must reference the Design System Registry.
- Developer Agent must refuse (or warn) when deviating from approved design tokens.

---

### 3.2.3 User-Oriented Timeline Details

**Priority:** HIGH  
**Scope:** UI layer

The Workflow Timeline must expose a **Details** button on every task.

**Completed Tasks:**
- Popup shows business-value description in plain language.
- Example: *"Users will be able to create accounts, log in securely, reset their password, and manage their profile."*

**Pending / In-Progress Tasks:**
- Popup shows functional description, expected result, acceptance criteria, and justification.

**Acceptance Criteria:**
- A non-technical project owner can read any timeline item and understand its business value.
- Descriptions are auto-generated by the CTO Agent during `PROMPT-000` or `PROMPT-006` and stored in `phases.md`.

---

### 3.2.4 Task Click Interaction & Development History

**Priority:** HIGH  
**Scope:** UI layer + `orchestrator/core/`

The timeline becomes an **interactive project history**.

**Completed Task Popup:**
- Task objective.
- Development report (link to `.ai-governance/reports/developements/`).
- Architectural decisions referenced.
- Files modified list.
- Tests executed and results.
- CTO validation result (pass/fail, notes).
- Git commit / Pull Request references.

**Pending or In-Progress Task Popup:**
- Functional description.
- Expected result.
- Acceptance criteria checklist.
- Rationale: why this task is needed.

**Acceptance Criteria:**
- Every task click yields a rich, read-only audit popup.
- History is reconstructible even after application restart (persistent `.jsonl` event log).

---

## Inter-Version UX Balance Guideline (v3.2 → v3.3)

**Risk:** Delivering transparency and validation features (v3.2) before finalizing UX comfort (v3.3) may leave the interface feeling **austere or engineering-heavy** during the v3.2 release window.

**Mitigation Strategy:**
- **v3.2.x Patch Releases:** Ship quick-win UI polish items (dark mode, basic animations, keyboard shortcuts) as patch releases within v3.2 so the interface never regresses in perceived quality.
- **Design-First Rule:** Every new transparency panel (mission dossier viewer, audit history popup, timeline details) must pass a **design review** before merge. No raw data dumps allowed.
- **Parallel Tracks:** The v3.3 team may begin interface work in parallel with v3.2 transparency work, merging behind feature flags.
- **Non-Technical Stakeholder Test:** Before v3.2 ships, a non-technical user must successfully read the timeline and understand task value without assistance.

---

## Version 3.3 — UX Polish & Interface Intelligence

**Theme:** The orchestrator itself must feel like a polished, professional desktop application.

**Note:** The three features below (3.3.1–3.3.3) are direct user-requested priorities. They are not cosmetic afterthoughts; they determine whether the platform feels trustworthy and production-grade to a non-technical project owner.

### 3.3.1 User Experience Polishing

**Priority:** HIGH  
**Scope:** UI layer (`orchestrator-desktop/ui/`)

**Focus Areas:**
- Reduce cognitive load: every screen must have a clear primary action.
- Keyboard shortcuts for all common actions (new project, approve, reject, next task).
- Undo / redo for workflow state transitions (with snapshot recovery).
- Onboarding tour for first-time users.
- Contextual help tooltips on governance terms.

**Acceptance Criteria:**
- First-time user can create and advance a project without reading documentation.
- No dead-end screens; every state has a recommended next action.

---

### 3.3.2 Responsive Behavior & Adaptive Layouts

**Priority:** HIGH  
**Scope:** UI layer

- The desktop UI must adapt gracefully to window resizing.
- Collapsible side panels (project tree, task details, logs).
- Responsive timeline: compact view for small widths, detailed view for large widths.
- Support for multiple monitor setups: drag panels to secondary screens.

**Acceptance Criteria:**
- Minimum supported window size: 1024x768 without horizontal scrolling.
- All layout breakpoints tested on macOS, Windows, and Linux.

---

### 3.3.3 Interface Quality Improvements

**Priority:** HIGH  
**Scope:** UI layer

- Smooth animations for state transitions (using `react-native-reanimated` equivalents or native desktop animation frameworks).
- Consistent iconography across all panels (using a single icon library).
- Dark mode support with system-level detection.
- High-DPI / Retina display support.
- Reduced motion accessibility option.

**Acceptance Criteria:**
- UI feels native to the host OS while maintaining brand consistency.
- Accessibility audit passes WCAG 2.1 AA minimum.

---

## Version 3.4 — Dynamic Agent Configuration & Advanced Governance

**Theme:** Evolve from static prompt templates to an intelligent, self-tuning agent management system.

**Note:** The three features below (3.4.1–3.4.3) are direct user-requested priorities for platform intelligence. They move the orchestrator from a rigid script executor to an adaptive governance engine.

### 3.4.1 Dynamic AI Agent Configuration

**Priority:** HIGH  
**Scope:** `orchestrator/core/` + `ai-framework/claude/`

- Allow per-project customization of agent behavior without modifying global templates.
- Per-project `agent-config.yaml` overrides:
  - CTO review strictness (lenient / standard / strict).
  - Developer Agent creativity vs. conformity balance.
  - Maximum retry loops for validation failures.
  - Preferred LLM model per agent role (Claude, GPT-4, Gemini, local models).
- Runtime agent switching: the Product Owner can request a different model for the next task if the current one underperforms.

**Acceptance Criteria:**
- Configuration changes apply only to the active project.
- Global templates remain untouched; overrides are merged at runtime.

---

### 3.4.2 Advanced Project Governance

**Priority:** HIGH  
**Scope:** Governance engine + UI

- **Multi-project health dashboard:** aggregate view of all projects in `Projects/` showing status, risk level, and next milestone.
- **Cross-project rule inheritance:** a global `ai-framework/claude/rules.md` can be versioned and inherited by all projects; per-project rules only contain deltas.
- **Governance drift detection:** the system warns when a project's architecture or rules deviate from inherited standards.
- **Dependency mapping:** visual graph of inter-project dependencies (e.g., mobile → web API).

**Acceptance Criteria:**
- A user managing 10+ projects can see health status in under 5 seconds.
- Drift warnings include actionable remediation steps.

---

### 3.4.3 More Intelligent Workflow Automation

**Priority:** HIGH  
**Scope:** `orchestrator/core/workflow_engine.py`

- **Auto-advance on trivial tasks:** if a task is purely boilerplate (e.g., "Initialize `.gitignore`"), the CTO can auto-approve after pattern matching.
- **Smart task reordering:** if a dependency task is delayed, the CTO suggests parallelizable tasks to the user.
- **Risk-based gating:** high-complexity tasks require stricter validation; low-complexity tasks use fast-track review.
- **Self-healing recovery:** if a crash occurs mid-task, the system restores state and offers to resume or restart from the last safe checkpoint.

**Acceptance Criteria:**
- No workflow automation bypasses the human approval gate for critical decisions.
- Automation transparency: every auto-decision is logged with rationale.

---

## Version 4.0 — Ecosystem & Multi-Project Intelligence

**Theme:** Scale from single-project orchestration to a true AI-powered engineering ecosystem.

### 4.0.1 Mobile Application Dependency Management

**Priority:** MEDIUM  
**Scope:** Project loader + cross-project references

- Explicit support for **mobile apps that depend on a web backend** already in `Projects/`.
- When a mobile project is created or adopted:
  - The CTO detects API contract files (OpenAPI, GraphQL schemas, tRPC routers).
  - Cross-project validation ensures the mobile client's expected endpoints match the web backend's exposed routes.
  - Breaking changes in the web app block mobile app advancement until the mobile code is updated.
- Shared type generation: a change to the web backend's DTOs auto-generates TypeScript types for the mobile project.

**Acceptance Criteria:**
- Adding a new API endpoint in the web app triggers a notification in the linked mobile project.
- Mobile app cannot be marked v1.0-ready if its backend dependency is not also v1.0-ready.

---

### 4.0.2 Cross-Project Design System Sharing

**Priority:** LOW  
**Scope:** `ai-framework/` + `Projects/`

- A Design System approved in one project can be promoted to a **Global Design System** reusable by other projects.
- Versioned design tokens (colors, typography, spacing) shared via a central registry.
- Projects can opt-in to inherit or override specific tokens.

**Acceptance Criteria:**
- Updating a global token propagates to all opted-in projects with a change request workflow.

---

### 4.0.3 Enterprise-Grade Audit Trails & Compliance

**Priority:** LOW  
**Scope:** `orchestrator/core/` + persistence layer

- Immutable, cryptographically signed event log for every workflow action.
- Exportable compliance reports (PDF/JSON) for external auditors.
- Role-based access control for multi-user deployments.
- Data retention policies per project.

**Acceptance Criteria:**
- Every decision, approval, rejection, and code change is traceable to a unique event ID.
- Tamper detection: any manual file edit outside the orchestrator invalidates the audit signature.

---

## Version 4.1 — API Bridge & Agent Dispatch

**Theme:** Replace manual prompt copy-paste with autonomous API-driven execution, leveraging free-tier models for zero-cost testing.

**Priority:** HIGH  
**Scope:** `orchestrator/core/` + API layer

---

### 4.1.1 API Bridge & Agent Dispatch

**Priority:** HIGH  
**Scope:** Core orchestrator

Replace the current manual "Lancer Agent" (copy-paste prompt) workflow with an automated JSON-over-HTTP dispatch layer.

- The orchestrator constructs the complete prompt payload (system instructions + context + user message).
- Serializes it as a structured JSON request.
- Dispatches to the configured LLM provider API.
- Parses the response and feeds it back into the workflow engine.

**Provider Abstraction:**
- Support for multiple providers: Anthropic (Claude), OpenAI (GPT-4), Google (Gemini), local (Ollama), Groq, Together AI.
- Provider selected per agent role via `agent-config.yaml`.
- Automatic fallback chain: if Provider A fails or rate-limits, retry with Provider B.

**Acceptance Criteria:**
- Zero manual copy-paste for any workflow step.
- Response time < 5 seconds for standard prompts, < 30 seconds for complex architectural reviews.
- Graceful degradation if API is unavailable (queue + retry).

---

### 4.1.2 Free-Tier & Testing Strategy

**Priority:** MEDIUM  
**Scope:** Configuration

During the testing/validation period (pre-production), the platform must remain usable without incurring charges.

**Recommended Free-Tier Stack for Testing:**

| Role | Recommended Model | Provider | Notes |
|:---|:---|:---|:---|
| **Developer Agent** | Llama 3 70B or Mixtral 8x7B | Groq (free tier) | Extremely fast inference, generous free limits. Good for code generation. |
| **Developer Agent (alt)** | Gemini 1.5 Flash | Google AI Studio | Very fast, large context window, generous free quota. |
| **Developer Agent (local)** | CodeLlama / Llama 3 | Ollama / LM Studio | Truly free, zero API calls. Requires local GPU for acceptable speed. |
| **CTO Agent (testing)** | Gemini 1.5 Pro | Google AI Studio | Strong reasoning, large context, generous free tier. Can substitute for Claude during testing. |
| **CTO Agent (production)** | Claude 3.5 Sonnet | Anthropic | Premium quality for architecture and validation. Paid. |

**Strategy:**
- Use **Groq + Google AI Studio** for the entire testing phase to validate prompts and workflows at zero cost.
- Migrate CTO Agent to **Claude 3.5 Sonnet** only when entering production-grade projects requiring architectural rigor.
- Keep Developer Agent on cheap/free models permanently; the CTO review layer ensures quality regardless of the developer model's capability.

**Acceptance Criteria:**
- A complete project (initialization → 10 tasks → validation) can be executed end-to-end on free tiers.
- Migration path from free tier to paid tier is a single configuration change (`agent-config.yaml`).

---

### 4.1.3 Response-to-Action Transformation Engine

**Priority:** HIGH  
**Scope:** `orchestrator/core/workflow_engine.py`

The critical leap from "API call" to "autonomous system" is the transformation of the LLM's textual response into concrete, verifiable actions.

**Problem:** A raw LLM response is unstructured prose. The orchestrator cannot safely parse intent from free-form text. A misunderstood instruction could corrupt files, skip validation gates, or loop indefinitely.

**Solution — Structured Action Protocol:**

The CTO and Developer Agents must output responses in a **declarative action format** (e.g., JSON or a strict markup block) that the orchestrator can parse deterministically.

Each response contains:
1. **Reasoning Block** *(optional, for auditability)* — human-readable explanation of the decision.
2. **Action Manifest** — a machine-parseable list of intents.

**Supported Intents (CTO Agent):**

| Intent | Payload | Effect |
|:---|:---|:---|
| `EMIT_PROMPT` | `{ target: "PROMPT-001", task_id: "...", context: {...} }` | Generates a new prompt payload for the Developer Agent. |
| `UPDATE_STATUS` | `{ phase: "...", current_task: "...", state: "..." }` | Mutates `status.md` with validated next state. |
| `WRITE_GOVERNANCE` | `{ file: "architecture.md", content: "..." }` | Overwrites a governance file inside `.ai-governance/`. |
| `REQUEST_APPROVAL` | `{ task_id: "...", summary: "...", options: [...] }` | Blocks workflow; presents a UI approval gate to the Product Owner. |
| `REJECT_DEVELOPMENT` | `{ task_id: "...", feedback: "...", correction_prompt: "..." }` | Emits a correction request (PROMPT-003_CORRECTION). |
| `CREATE_ADR` | `{ title: "...", decision: "...", context: "..." }` | Appends a new ADR to `decisions.md`. |
| `SUGGEST_CHANGE` | `{ description: "...", impact: "...", cost_estimate: "..." }` | Triggers PROMPT-100 (Change Request Analysis). |

**Supported Intents (Developer Agent):**

| Intent | Payload | Effect |
|:---|:---|:---|
| `WRITE_FILE` | `{ path: "src/...", content: "...", encoding: "utf-8" }` | Creates or overwrites a file in the project workspace. |
| `PATCH_FILE` | `{ path: "src/...", search: "...", replace: "..." }` | Applies a surgical diff to an existing file. |
| `DELETE_FILE` | `{ path: "src/...", reason: "..." }` | Removes a file, with mandatory justification. |
| `RUN_COMMAND` | `{ cmd: "npm test", cwd: "...", allowed: true }` | Executes a shell command within a sandboxed environment. |
| `SUBMIT_REPORT` | `{ type: "development", task_id: "...", body: "..." }` | Writes to `.ai-governance/reports/developements/`. |
| `EMIT_VALIDATION` | `{ task_id: "...", result: "PASS | FAIL", details: "..." }` | Signals completion and readiness for CTO review. |

**Validation & Safety:**

- **Schema validation:** every action manifest is validated against a JSON Schema before execution. Unknown intents are rejected.
- **Sandbox enforcement:** `WRITE_FILE` and `RUN_COMMAND` are restricted to the project directory. Escapes trigger an immediate halt and alert.
- **Idempotency:** the orchestrator tags every action with a unique `action_id`. Replayed responses with the same `action_id` are ignored (prevents double-execution on retry).
- **Dry-run mode:** the Product Owner can preview every action before the orchestrator executes it. Especially critical for `DELETE_FILE` and `RUN_COMMAND`.

**Acceptance Criteria:**
- 100% of LLM responses that mutate project state are parseable as structured action manifests.
- A malformed or unparseable response does not crash the workflow; it triggers a retry loop with a correction prompt.
- Every executed action is reversible via snapshot restoration.

---

## Version 4.2 — Multi-Agent Thread Orchestration & Token Optimization

**Theme:** Passer du dispatch monothread (1 agent = 1 appel) à un orchestrateur multi-threads persistants avec gestion du cycle de vie des contextes.

### 4.2.1 Agent Profile Registry & Inheritance

**Priority:** HIGH  
**Scope:** `ai-framework/agents/` + orchestrator core

- Le CTO génère (lors du PROMPT-000 / PROMPT-006) :
  - `profiles/`
    - `base-developer/` → `skills.md`, `rules.md` (workflow, qualité, tests communs)
    - `backend-developer/`, `frontend-developer/`, `mobile-developer/`, `qa-reviewer/` → `skills.md`, `rules.md` (spécifiques uniquement)
  - `agents.yaml` — mapping des rôles vers les profils

**Acceptance Criteria:**
- Un profil spécialisé n'écrase pas le profil de base ; il le fusionne.
- L'héritage est résolu au chargement du thread, pas à chaque prompt.

---

### 4.2.2 Thread-per-Profile Lifecycle Management

**Priority:** HIGH  
**Scope:** `orchestrator/core/thread_manager.py`

- À l'initialisation du projet, l'orchestrateur lit `agents.yaml` et crée un thread long-pollant par profil :
  - `THREAD_CTO`
  - `THREAD_BACKEND`
  - `THREAD_FRONTEND`
  - `THREAD_MOBILE`
  - `THREAD_QA`
- Chaque thread reçoit **une seule fois** son profil complet (base + spécialisé) via l'API Bridge.
- Par la suite, seuls sont envoyés :
  - `TASK-{id}`
  - `Relevant architecture:` (extrait découpé)
  - `Relevant decisions:` (ADR ciblés)

**Acceptance Criteria:**
- Un Developer Agent ne reçoit plus son profil + toutes les règles à chaque tâche.
- La taille moyenne d'un prompt de tâche est réduite de >60 %.

---

### 4.2.3 Decoupled Governance Documents

**Priority:** MEDIUM  
**Scope:** Governance engine

- Remplacer `architecture.md` monolithique par :
  ```
  architecture/
  ├── backend.md
  ├── frontend.md
  ├── mobile.md
  ├── database.md
  └── security.md
  ```
- Le Mission Dossier (v3.2.1) ne référence que le fichier pertinent au profil cible.

**Acceptance Criteria:**
- Un task Backend ne charge que `architecture/backend.md`.

---

### 4.2.4 Phase Summary & Thread Rotation

**Priority:** HIGH  
**Scope:** `orchestrator/core/` + persistence layer

**Phase Summaries:**
- À la fin de chaque phase, le CTO génère :
  ```
  memory/
  ├── phase-01-summary.md
  ├── phase-02-summary.md
  ```
- Contenu : `Completed`, `Decisions`, `Open Risks`.
- Ces résumés remplacent l'historique complet pour les prompts suivants.

**Thread Rotation:**
- Quand un thread approche la limite de messages (ex: 500), l'orchestrateur :
  1. Demande à l'agent : `Generate backend summary.`
  2. Sauvegarde : `memory/backend-summary-v{N}.md`
  3. Crée `THREAD_BACKEND_V2`
  4. Injecte : `Backend Profile` + `Backend Summary v{N}`
  5. Archive l'ancien thread (read-only)

**Acceptance Criteria:**
- Aucune perte de contexte fonctionnel lors de la rotation.
- Le coût token par tâche reste stable sur la durée du projet.

---

### 4.2.5 Context Window Budget & Cost Optimization

**Priority:** MEDIUM  
**Scope:** Core + Cost Intelligence (v5.1.2)

- Intégration avec le tracking de tokens (v5.1.2) :
  - Mesurer le "context overhead" par thread.
  - Déclencher la rotation automatiquement à un seuil configurable.

**Acceptance Criteria:**
- La rotation est pilotée par métrique, pas manuellement.

---

## Version 5.0 — AI Software Governance Platform

**Priority:** LONG-TERM VISION  
**Scope:** Entire ecosystem

AI Orchestrator Desktop evolves into a full **AI Software Governance Platform**.

**Managed Domains:**
- Product vision alignment.
- Technical architecture governance.
- Design consistency at scale.
- Development execution with autonomous AI agents.
- Multi-agent collaboration orchestration.
- Git history and code provenance.
- Quality validation and continuous improvement.
- Long-term maintainability forecasting.

**Human-in-the-Loop Guarantee:**
- The human user remains the **final decision maker** for all strategic, architectural, and design decisions.
- AI CTO and Developer Agents act as a **disciplined engineering team**, never as autonomous product owners.
- Every AI action is explainable, reversible, and auditable.

**Acceptance Criteria:**
- A Fortune 500 engineering team can adopt the platform for mission-critical software development.
- The platform certifiably improves delivery speed, code quality, and architectural consistency compared to unmanaged AI coding.

---

## Version 5.1 — Cost Intelligence & API Bridge

**Theme:** Transform the orchestrator from a manual prompt-copying tool into an autonomous API-driven AI engineering platform, with full cost observability and optimization.

**Priority:** LONG-TERM  
**Scope:** `orchestrator/core/` + API layer

---

### 5.1.2 Cost Intelligence & Token Tracking

**Priority:** HIGH  
**Scope:** Core + UI

**Tracking Layer:**
- Every API call logs: `timestamp`, `prompt_id`, `task_id`, `agent_role`, `model`, `provider`, `input_tokens`, `output_tokens`, `cost_usd`.
- Persistent ledger: `.ai-governance/reports/cost-ledger.jsonl`.
- Real-time dashboard in UI: cost per project, per phase, per agent, per prompt type.

**Budget Controls:**
- Per-project budget allocation (e.g., $100 for MVP).
- Per-phase soft limits (warning at 80%, hard stop at 100% optional).
- Alert system: notification when approaching budget threshold.

**Cost Optimization Strategies:**
- **Model tiering:** Developer Agent uses cheaper models (Claude Haiku, GPT-3.5, Llama 3 via Groq); CTO Agent uses premium models (Claude Opus, GPT-4) only when necessary.
- **Context summarization:** if historical context exceeds token threshold, auto-summarize before injection.
- **Prompt caching:** identical or near-identical prompts reuse previous responses (with checksum validation).
- **Batching:** group trivial tasks into a single multi-part prompt when safe.

**Acceptance Criteria:**
- Product Owner can see real-time cost for any project in < 2 seconds.
- Cost overruns are preventable via configurable gates.
- Historical cost data is exportable (CSV/JSON).

---

### 5.1.3 Cost-Driven Workflow Governance

**Priority:** MEDIUM  
**Scope:** Governance engine

Prevent cost from becoming a weapon against quality.

**Rules:**
- Cost metrics are **read-only** for the Product Owner during active workflow phases. No "skip review to save money" button.
- Budget overruns trigger a **change request** (PROMPT-100), not an automatic bypass.
- The CTO Agent may suggest cost optimizations (model swap, context reduction) but the Product Owner must approve.
- All cost optimizations are logged as ADRs in `decisions.md`.

**Acceptance Criteria:**
- No workflow quality gate can be bypassed for cost reasons without human approval.
- Cost decisions are auditable and reversible.

---

## Summary Table

| Version | Feature | Priority | Scope |
|:---|:---|:---|:---|
| **v3.1** | Enhanced PROMPT-000 (Team Architecture, Tasks, Versions) | CRITICAL | `prompt-catalog.md` |
| **v3.1** | PROMPT-006 (Existing Project Onboarding) | CRITICAL | `prompt-catalog.md` + engine |
| **v3.1** | GitHub Repository Management | CRITICAL | Core + UI |
| **v3.1** | CTO-Controlled Development Gate | CRITICAL | Core + UI |
| **v3.2** | Automated Mission Dossier Compilation | HIGH | Core |
| **v3.2** | Design Governance & Design System Approval | HIGH | UI + governance |
| **v3.2** | User-Oriented Timeline Details | HIGH | UI |
| **v3.2** | Task Click Interaction & Development History | HIGH | UI + Core |
| **v3.3** | User Experience Polishing | HIGH | UI |
| **v3.3** | Responsive Behavior & Adaptive Layouts | HIGH | UI |
| **v3.3** | Interface Quality Improvements | HIGH | UI |
| **v3.4** | Dynamic AI Agent Configuration | HIGH | Core + templates |
| **v3.4** | Advanced Project Governance | HIGH | Governance engine |
| **v3.4** | More Intelligent Workflow Automation | HIGH | Core |
| **v4.0** | Mobile Application Dependency Management | MEDIUM | Project loader |
| **v4.0** | Cross-Project Design System Sharing | LOW | Framework |
| **v4.0** | Enterprise-Grade Audit Trails | LOW | Core |
| **v4.1** | API Bridge & Agent Dispatch | HIGH | Core |
| **v4.1** | Free-Tier & Testing Strategy | MEDIUM | Configuration |
| **v4.1** | Response-to-Action Transformation Engine | HIGH | Core |
| **v4.2** | Agent Profile Registry & Inheritance | HIGH | `ai-framework/agents/` |
| **v4.2** | Thread-per-Profile Lifecycle Management | HIGH | Core |
| **v4.2** | Decoupled Governance Documents | MEDIUM | Governance engine |
| **v4.2** | Phase Summary & Thread Rotation | HIGH | Core |
| **v4.2** | Context Window Budget & Cost Optimization | MEDIUM | Core + UI |
| **v5.0** | AI Software Governance Platform (Vision) | LONG-TERM | Ecosystem |
| **v5.1** | Cost Intelligence & Token Tracking | HIGH | Core + UI |
| **v5.1** | Cost-Driven Workflow Governance | MEDIUM | Governance engine |