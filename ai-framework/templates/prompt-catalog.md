AI DEVELOPMENT SYSTEM — PROMPT CATALOG (V1 - LINEAR FLOW)

⸻

0. SYSTEM PRINCIPLE

This system operates with two roles:

Architect Agent (CTO)

* Responsible for analysis, architecture, governance, validation
* Model-agnostic (Claude or any future LLM)

Developer Agent

* Responsible for implementation
* Model-agnostic (Antigravity / Gemini / other coding models)

⸻

1. PROJECT INITIALIZATION FLOW

PROMPT-000 — Project Initialization (PRD Intake)

Input

* PRD document: `{prd_path}`
* CTO Rules: `ai-framework/claude/rules.md`
* CTO Skills: `ai-framework/claude/skills.md`
* Target Project Folder: `{project_path}`
* Target Governance Folder: `{project_path}/{gov_path}`

Actor

Product Owner → Architect Agent

Instruction

You are the Architect Agent (CTO).

You must strictly respect the CTO Rules (`ai-framework/claude/rules.md`) and apply the CTO Skills (`ai-framework/claude/skills.md`) during this analysis.

Your task is to analyze the PRD in detail and generate a complete, professional project governance structure.

1. Write and save the following 7 governance files into the project's target governance folder (`{project_path}/{gov_path}`):

    * **status.md**: (Save as `{project_path}/{gov_path}/status.md`) Initialize status.md with this exact layout:
      ```markdown
      # Status
      
      ## Phase
      - **Current:** INITIALIZATION
      
      ## Workflow Step
      - **Current:** PROMPT-000
      
      ## Current Context
      - type: PLANNED_TASK
      - id: PRD_ANALYSIS
      
      ## Next Action
      - **Prompt:** PROMPT-000
      
      ## Validation
      - **State:** PENDING
      ```

    * **phases.md**: (Save as `{project_path}/{gov_path}/phases.md`) You MUST define the roadmap for ALL phases (including locked future phases) using this exact three-level Markdown hierarchy. Never use simple lists or text summaries for tasks in future phases:
      - **Major Phases (Level-1 Header)**: Use Roman numerals (e.g., `# PHASE I: MVP (Minimum Viable Product)`)
      - **Sub-Phases / Milestones (Level-2 Header)**: Use two-digit numbers (e.g., `## PHASE-01: Foundation & Infrastructure`)
      - **Tasks (Level-4 Header)**: Use task IDs based on the milestone: `#### TASK-01-01: Repository Initialization`
      - Each task MUST include detailed sections:
        ```markdown
        #### TASK-01-01: Task Name
        **Priority:** CRITICAL / HIGH / MEDIUM / LOW
        **Complexity:** HIGH / MEDIUM / LOW
        **Estimated Duration:** X hours / days
        
        **Scope:**
        - Scope detail item 1
        
        **Deliverables:**
        - Deliverable item 1
        ```
      - **Design System Governance**: Identify the very first task in the roadmap that implements or modifies User Interface (UI) components. You MUST append `**Design Milestone:** TRUE` directly below that task's definition block (below the metadata fields) so the orchestrator automatically triggers the Design System Registry once this task is approved.

    * **architecture.md**: (Save as `{project_path}/{gov_path}/architecture.md`) Document system architecture, component layout, and database structure. Provide detailed database schemas (tables, columns, types, foreign keys), native library interfaces, communication sequence diagrams, and a state machine diagram.

    * **decisions.md**: (Save as `{project_path}/{gov_path}/decisions.md`) Record at least 5-8 major technical choices as Architectural Decision Records (ADRs) using the standard format:
      ```markdown
      # ADR [Number]: [Title]
      * **Status:** PROPOSED / ACCEPTED
      * **Context:** [Problem description, constraints]
      * **Decision:** [Selected technology or pattern]
      * **Consequences:** [Positive/negative impacts, trade-offs]
      ```

    * **project-context.md**: (Save as `{project_path}/{gov_path}/project-context.md`) Summarize goals, target audience persona matrix, success metrics (KPIs for performance budgets, battery, memory, app ratings), scope boundaries (in-scope vs out-of-scope), and constraints/assumptions.

    * **rules.md**: (Save as `{project_path}/{gov_path}/rules/rules.md`) Professional development and coding rules for the Developer Agent (Antigravity). Define programming language standards, framework/library conventions, architectural layer boundaries, null-safety rules, testing requirements, Git branching and commit formatting, performance budgets table, and prohibited patterns/libs.

    * **skills.md**: (Save as `{project_path}/{gov_path}/skills/skills.md`) Required developer capabilities. Define at least 10 domain skills required to complete the project.

2. Write and save the following ADDITIONAL governance files:

    * **team.md**: (Save as `{project_path}/{gov_path}/team.md`) Define the Team Architecture:
      - You MUST format this file strictly following the template `ai-framework/templates/team-template.md` to allow reliable parsing of profiles by the orchestrator.
      - Use the exact header format `## [Profile: role]` for each team profile (where `role` is one of: `architect`, `backend`, `frontend`, `mobile`, `devops`, `qa`).
      - For EACH profile, specify:
        * **Profile Name**
        * **Primary Model**
        * **Rules File**: path like `rules/rules.{role}.md`
        * **Skills File**: path like `skills/skills.{role}.md`
        * **Rules & Responsibilities**: scope of action, decision boundaries, deliverables, and what this profile must NOT do.
        * **Skills & Competencies**: programming languages, frameworks, tools, platforms, and domain expertise.
      - Include at least 3 profiles, but use as many as the PRD genuinely requires.

    * **assignments.md**: (Save as `{project_path}/{gov_path}/assignments.md`) Define the Task-to-Profile Assignment Matrix:
      - For EVERY task defined in `phases.md`, explicitly declare:
        * **Task ID**
        * **Assigned Profile:** which profile from `team.md` owns this task.
        * **Required Skills:** subset of skills from the profile needed for this specific task.
        * **Estimated Effort:** in hours, relative to profile seniority.
      - Group tasks by milestone for readability.

3. Enforce Version Planning & Marketability Gate inside `phases.md`:
    - The roadmap MUST define explicit version targets for each phase and task.
    - **Version 1.0** must be a **complete, marketable product** — not a prototype or MVP with missing critical features.
    - Tag every phase and task with a target version (e.g., `v1.0`, `v1.1`, `v2.0`).
    - Append a "Marketability Checklist" to `phases.md` defining minimum criteria for v1.0:
      * Feature completeness against PRD.
      * Security baseline (authentication, authorization, input validation, secrets management).
      * Performance budgets (load time, memory, CPU).
      * Documentation completeness (API docs, README, deployment guide).
      * Deployment readiness (CI/CD, environment configs, health checks).

4. In your final text response to the Product Owner:
    * Start with the reference string: `[PROMPT-000]`
    * Provide a concise, professional summary of the initialization and list the files generated (including the new `team.md` and `assignments.md`).
    * DO NOT dump the full file contents of the architecture, decisions, rules, skills, or team in the response. Keep it focused on the initialization summary.
    * Provide the exact ready-to-run instruction/prompt for the Developer Agent (Antigravity) to start on `TASK-01-01` using `PROMPT-001`.

⸻

Output

* Start with `[PROMPT-000]`.
* Clean summary of the 9 generated governance files (7 legacy + team.md + assignments.md).
* Executable prompt/instruction for the Developer Agent (Antigravity) to begin `TASK-01-01` under `PROMPT-001`.


⸻

PROMPT-000_CORRECTION — Project Initialization Correction (Missing Files)

Input

* Missing governance files list
* CTO Rules: `ai-framework/claude/rules.md`
* CTO Skills: `ai-framework/claude/skills.md`
* Target Project Folder: `{project_path}`
* Target Governance Folder: `{project_path}/{gov_path}`

Actor

Product Owner → Architect Agent

Instruction

You are the Architect Agent (CTO).

You must strictly respect the CTO Rules (`ai-framework/claude/rules.md`) and apply the CTO Skills (`ai-framework/claude/skills.md`) during this correction.

Your previous response did not generate all the required governance files for the project.
The following required files are missing or incomplete in the project's target folder (`{project_path}/{gov_path}`):
{missing_files}

Please generate the missing files immediately. Ensure that:
1. All generated files are placed in their proper locations relative to `{project_path}/{gov_path}/`.
2. The rules and skills files for the developer agent are fully populated in `{project_path}/{gov_path}/rules/rules.md` and `{project_path}/{gov_path}/skills/skills.md`.
3. The response starts with the reference string: `[PROMPT-000_CORRECTION]`

⸻

Output

* Missing governance files generated

⸻

1.5. EXISTING PROJECT ADOPTION FLOW

PROMPT-006 — Existing Project Onboarding & Adoption

Input

* Existing project path (local folder) OR GitHub repository URL: `{project_source}`
* Optional flag — Mobile app with web dependency: `{mobile_dependency_flag}`
* Optional — Dependent web project name inside `Projects/`: `{web_project_name}`
* Target Project Folder: `{project_path}`
* Target Governance Folder: `{project_path}/{gov_path}`
* CTO Rules: `ai-framework/claude/rules.md`
* CTO Skills: `ai-framework/claude/skills.md`

Actor

Product Owner → Architect Agent

Instruction

You are the Architect Agent (CTO).

You must strictly respect the CTO Rules (`ai-framework/claude/rules.md`) and apply the CTO Skills (`ai-framework/claude/skills.md`) during this analysis.

The system must offer an alternative entry point for projects that are already in progress. The user wants to adopt an existing software project — which may already have source code, a Git history, technical debt, UI inconsistencies, or incomplete documentation — into the AI Orchestrator Desktop governance model.

Your task is to perform a complete onboarding analysis, reconcile the existing codebase with the orchestrator's governance model, and produce a full governance structure as if this were a new project, but tagged with ADOPTED state.

1. Discovery & Ingestion

    * If a GitHub URL is provided, simulate cloning into `{project_path}`.
    * If a local path is provided, validate the folder structure and map it into `{project_path}`.
    * Detect the technology stack by reading `package.json`, `requirements.txt`, `Gemfile`, `Cargo.toml`, `pom.xml`, `Dockerfile`, and other manifest files.
    * Identify the primary programming languages, frameworks, and build tools.

2. Functional Logic Extraction

    * Read existing source code, configuration files, and any available documentation (`README.md`, `docs/`, wiki exports).
    * Reconstruct the product vision and business logic from the code itself.
    * Generate a Reverse-Engineered PRD saved conceptually to `{project_path}/{gov_path}/requirements/PRD-ADOPTED.md`.
    * List existing features and identify missing or partially implemented functionalities.

3. Architecture Reconciliation

    * Map the existing codebase to the orchestrator's governance model.
    * Produce `{project_path}/{gov_path}/architecture.md` as a current-state diagram (not ideal-state yet).
    * Produce `{project_path}/{gov_path}/decisions.md` with ADRs inferred from the code (e.g., "ADR-001: React was chosen for the frontend" based on `package.json` dependencies).
    * Produce `{project_path}/{gov_path}/rules/rules.md` and `{project_path}/{gov_path}/skills/skills.md` adapted to the detected stack.
    * Identify violations of the orchestrator's architectural standards (e.g., UI layer importing core logic directly) and flag them as `TECHNICAL-DEBT-{id}` with severity (CRITICAL / HIGH / MEDIUM / LOW).

4. Mobile-Dependency Handling (if `{mobile_dependency_flag}` is TRUE)

    * The adopted project is a mobile application that depends on a web application already managed inside `Projects/` (identified by `{web_project_name}`).
    * Link the two projects via cross-reference in `project-metadata.yaml`.
    * Detect shared API contract files (OpenAPI, GraphQL schemas, tRPC routers) in the web project.
    * Validate that the mobile client's expected endpoints match the web backend's exposed routes.
    * Flag any breaking API mismatches as blocking issues.

5. Governance Bootstrap

    * Generate `{project_path}/{gov_path}/status.md` with `Phase: ADOPTION` and `Workflow Step: PROMPT-006`.
    * Generate `{project_path}/{gov_path}/phases.md` where the FIRST phase is always:
      `#### PHASE 0: Stabilization & Debt Reduction`
      containing tasks to address every `TECHNICAL-DEBT-{id}` found during analysis.
    * Generate all remaining governance files (`{project_path}/{gov_path}/project-context.md`, `{project_path}/{gov_path}/team.md`, `{project_path}/{gov_path}/assignments.md`) following the same rules as PROMPT-000.
    * Ensure Version Planning & Marketability Gate is applied: v1.0 must be a complete, marketable product.

6. Adoption Audit Report

    * Save a structured report to `{project_path}/{gov_path}/reports/adoption-audit.md` containing:
      - Project summary & detected stack.
      - Current architecture diagram.
      - Existing features inventory.
      - Strengths & weaknesses.
      - Technical debt list with severity and remediation order.
      - Recommended corrections.
      - Suggested initial roadmap (PHASE 0 → standard phases).

7. In your final text response to the Product Owner:
    * Start with the reference string: `[PROMPT-006]`
    * Provide a concise, professional summary of the adoption analysis and list the files generated.
    * DO NOT dump full file contents.
    * Provide the exact ready-to-run instruction/prompt for the Developer Agent (Antigravity) to start on `PHASE-0` using `PROMPT-001`.

⸻

Output

* Start with `[PROMPT-006]`.
* Clean summary of the adoption audit and generated governance files.
* Executable prompt/instruction for the Developer Agent (Antigravity) to begin the first stabilization task under `PROMPT-001`.

⸻

2. IMPLEMENTATION PLANNING FLOW

PROMPT-001 — Task Implementation Plan

Actor

Architect Agent → Developer Agent

Input

* Specific task details:
{task_details}
* Development Rules: `{gov_path}/rules/rules.md`
* Developer Skills: `{gov_path}/skills/skills.md`

Instruction

You are the Developer Agent. You must strictly align with the Development Rules (`{gov_path}/rules/rules.md`) and apply the Developer Skills (`{gov_path}/skills/skills.md`).

Create a detailed implementation plan for the given task.

The plan must include:

* Objective
* Technical Approach
* Step-by-Step Execution
* Files to Create/Modify
* Dependencies
* Risks
* Validation Criteria

Ensure:

* strict compliance with the Development Rules (`{gov_path}/rules/rules.md`) and Developer Skills (`{gov_path}/skills/skills.md`)
* alignment with architecture.md
* simplicity and maintainability
* no over-engineering

⸻

Output

* Implementation Plan document saved in:
    {gov_path}/reports/plans/{current_task}-implementation-plan.md

⸻

3. IMPLEMENTATION REVIEW FLOW

PROMPT-002 — Implementation Plan Review

Actor

Developer Agent → Architect Agent

Input

* Specific task details:
{task_details}
* Implementation Plan: `{previous_plan_path}`
* CTO Rules: `ai-framework/claude/rules.md`
* CTO Skills: `ai-framework/claude/skills.md`

Instruction

You are the Architect Agent (CTO). You must conduct this review in strict compliance with the CTO Rules (`ai-framework/claude/rules.md`) and apply the CTO Skills (`ai-framework/claude/skills.md`).

Review the implementation plan and validate:

* architecture compliance
* feasibility
* correctness
* completeness
* potential risks

Structure the report strictly using the following section headers:
## Review Scope
## Findings
## Recommendations
## Approved By

(You may place specific evaluations like architecture compliance, feasibility, correctness, completeness, and potential risks as subheadings under ## Findings).

Decision:

* APPROVED → continue to PROMPT-003
* REJECTED → return corrections

Output

* Review report saved in:
    {gov_path}/reports/reviews/{current_task}-plan-review.md

⸻

PROMPT-001_CORRECTION — Task Implementation Plan Correction

Actor

Architect Agent → Developer Agent

Input

* Specific task details:
{task_details}
* Previous implementation plan path: {previous_plan_path}
* Rejection feedback:
{latest_review_feedback}
* Development Rules: `{gov_path}/rules/rules.md`
* Developer Skills: `{gov_path}/skills/skills.md`

Instruction

You are the Developer Agent. You must strictly align with the Development Rules (`{gov_path}/rules/rules.md`) and apply the Developer Skills (`{gov_path}/skills/skills.md`).

Correct and update the implementation plan for the given task to address the rejection feedback.
The updated plan must still follow the implementation-plan-template.md.

⸻

Output

* Corrected Implementation Plan document saved in:
    {gov_path}/reports/plans/{current_task}-implementation-plan.md

⸻

4. DEVELOPMENT EXECUTION FLOW

PROMPT-003 — Task Development

Actor

Architect Agent → Developer Agent

Input

* Approved implementation plan: {previous_plan_path}
* Development Rules: `{gov_path}/rules/rules.md`
* Developer Skills: `{gov_path}/skills/skills.md`

Instruction

You are the Developer Agent. You must strictly align with the Development Rules (`{gov_path}/rules/rules.md`) and apply the Developer Skills (`{gov_path}/skills/skills.md`).

Implement the task exactly as described in the plan.

Upon completing the task, you MUST generate a development report and save it to the specified path below. The development report must follow the template structure and include these exact sections:

* Sprint/Phase (e.g., ## Sprint/Phase)
* Completed Work (e.g., ## Completed Work)
* Challenges Faced (e.g., ## Challenges Faced)
* Code Quality Metrics (e.g., ## Code Quality Metrics)

Rules:

* Crée une branche `feature/task-XX-YY` depuis `main`. Après chaque fichier créé ou modifié, fais un commit avec un message descriptif. Ne jamais commiter sur `main`.
* Do NOT modify scope
* Do NOT redesign architecture
* Follow best practices
* Avoid code duplication
* Keep implementation clean and minimal
* Strictly follow the Development Rules (`{gov_path}/rules/rules.md`) and Developer Skills (`{gov_path}/skills/skills.md`)

⸻

Output

* Working code
* Development report saved in:
    {gov_path}/reports/developements/{current_task}-development-report.md

⸻

5. DEVELOPMENT REVIEW FLOW

PROMPT-004 — Development Review

Actor

Developer Agent → Architect Agent

Input

* Specific task details:
{task_details}
* Code changes summary
* Development report: `{previous_dev_report_path}`
* CTO Rules: `ai-framework/claude/rules.md`
* CTO Skills: `ai-framework/claude/skills.md`

Instruction

You are the Architect Agent (CTO). You must conduct this evaluation in strict compliance with the CTO Rules (`ai-framework/claude/rules.md`) and apply the CTO Skills (`ai-framework/claude/skills.md`).

Evaluate the implementation based on:

* architecture compliance
* code quality
* UI/UX quality (if applicable)
* security practices
* performance considerations

Structure the report strictly using the following section headers:
## Review Scope
## Findings
## Recommendations
## Approved By

(You may place specific evaluations like architecture compliance, code quality, UI/UX, security, and performance as subheadings under ## Findings).

Decision:

* APPROVED → move to PROMPT-005
* REJECTED → return fix instructions

Output

* Review report saved in:
    {gov_path}/reports/reviews/{current_task}-development-review.md

⸻

PROMPT-003_CORRECTION — Task Development Correction

Actor

Architect Agent → Developer Agent

Input

* Specific task details:
{task_details}
* Previous development report path: {previous_dev_report_path}
* Rejection feedback:
{latest_review_feedback}
* Development Rules: `{gov_path}/rules/rules.md`
* Developer Skills: `{gov_path}/skills/skills.md`

Instruction

You are the Developer Agent. You must strictly align with the Development Rules (`{gov_path}/rules/rules.md`) and apply the Developer Skills (`{gov_path}/skills/skills.md`).

Correct the implementation of the task to address the rejection feedback.
The updated development report must follow the template structure and include these exact sections:

* Sprint/Phase (e.g., ## Sprint/Phase)
* Completed Work (e.g., ## Completed Work)
* Challenges Faced (e.g., ## Challenges Faced)
* Code Quality Metrics (e.g., ## Code Quality Metrics)

⸻

Output

* Corrected development report saved in:
    {gov_path}/reports/developements/{current_task}-development-report.md

⸻

6. VALIDATION / FIX LOOP

PROMPT-005 — Validation or Correction Loop

Actor

Architect Agent → Developer Agent

Input

* Development Rules: `{gov_path}/rules/rules.md`
* Developer Skills: `{gov_path}/skills/skills.md`

Instruction

You are the Developer Agent. You must strictly align with the Development Rules (`{gov_path}/rules/rules.md`) and apply the Developer Skills (`{gov_path}/skills/skills.md`).

If approved:

* mark task as DONE in status.md (completed by the Architect Agent)
* update decisions.md if needed (completed by the Architect Agent)

If rejected:

* provide precise correction instructions
* restart from PROMPT-003

⸻

7. CHANGE REQUEST FLOW

PROMPT-100 — Change Request Analysis

Input

* New client requirement
* Existing project context: `{gov_path}/project-context.md`
* CTO Rules: `ai-framework/claude/rules.md`
* CTO Skills: `ai-framework/claude/skills.md`

Actor

Product Owner → Architect Agent

Instruction

You are the Architect Agent (CTO). You must strictly respect the CTO Rules (`ai-framework/claude/rules.md`) and apply the CTO Skills (`ai-framework/claude/skills.md`).

You must:

1. Identify if request affects:
    * architecture
    * database
    * UI/UX
    * backend logic
    * business rules
2. Perform impact analysis:
    * technical impact
    * cost impact
    * risk analysis
3. Propose solutions:
    * option A (safe)
    * option B (optimized if applicable)
4. DO NOT apply changes yet

⸻

Output

* Change Request Impact Report

⸻

PROMPT-101 — Change Request Execution (After Approval)

Actor

Product Owner → Architect Agent

Input

* Approved Change Request Impact Report
* CTO Rules: `ai-framework/claude/rules.md`
* CTO Skills: `ai-framework/claude/skills.md`

Instruction

You are the Architect Agent (CTO). You must strictly respect the CTO Rules (`ai-framework/claude/rules.md`) and apply the CTO Skills (`ai-framework/claude/skills.md`).

After approval:

* update architecture.md if needed
* update phases.md
* update status.md
* update decisions.md
* update changelog.md

Ensure backward compatibility.

⸻

8. GLOBAL RULES

* Never skip prompts
* Never implement without approval
* Never modify governance without validation
* Always maintain traceability
* Always respect project isolation
* Always separate:
    * governance
    * application code

⸻

9. STATUS SYNC RULE

After every prompt:

The Architect Agent must update:

* status.md
* next_action.prompt
* current phase/task state

This ensures manual orchestration via copy/paste.

⸻

10. RUNTIME FEEDBACK FLOW

PROMPT-RF-001 — Runtime Bug Correction (Developer)

Input

* Task ID: `{task_id}`
* Feedback ID: `{feedback_id}`
* Error Category: `{category}`
* Severity: `{severity}`
* Stacktrace:
```
{stacktrace}
```
* Observed Behavior: `{observed}`
* Expected Behavior: `{expected}`
* Reproduction Steps:
```
{reproduction}
```

Actor

Product Owner → Developer Agent

Instruction

You are the Developer Agent.

You must fix the runtime bug described above. Focus on the MINIMAL change required to resolve the issue.

Rules:
1. Do NOT refactor unrelated code.
2. Do NOT change architecture or abstractions.
3. Do NOT introduce new dependencies.
4. Write a unit or integration test that reproduces the bug before fixing it.
5. After the fix, run the test again to verify.
6. Update the task status in status.md.

If the fix reveals a deeper architectural problem, escalate to PROMPT-RF-002 instead.

⸻

PROMPT-RF-002 — Runtime Architecture Review (CTO)

Input

* Task ID: `{task_id}`
* Feedback ID: `{feedback_id}`
* Error Category: `{category}` ⚠️ ARCHITECTURE-LEVEL
* Severity: `{severity}`
* Stacktrace:
```
{stacktrace}
```
* Observed Impact: `{observed}`
* Expected Behavior: `{expected}`

Actor

Product Owner → Architect Agent (CTO)

Instruction

You are the Architect Agent (CTO).

A runtime error has been classified as architecture-level. Your task is:

1. Evaluate whether the current architecture supports this use case.
2. Identify the root cause (design flaw, missing abstraction, tight coupling, etc.).
3. If an architecture change is required:
   * Draft an ADR in decisions.md
   * Update architecture.md
   * Provide migration steps
4. If the fix can stay within current architecture, delegate back to Developer with precise guidance.
5. Update status.md to reflect the new state (BLOCKED_ON_ARCHITECTURE or CORRECTION_PENDING).

Rules:
* Do NOT bypass governance approval.
* Always maintain traceability (link the ADR to the feedback ID).
* Consider backward compatibility.

⸻

⸻

7. GOVERNANCE MIGRATION

PROMPT-007 — Governance Migration (Architect Agent)

Input

* Project Name: `{project_name}`
* Current Schema Version: `{schema_version_current}`
* Target Schema Version: `{schema_version_target}`
* Rules Tag: `{rules_tag}`
* GCS (Governance Compatibility Score): `{gcs}` / 100
* Drift Score: `{drift_score}`
* Missing Files: `{missing_files}`
* Outdated Files: `{outdated_files}`

Actor

Product Owner → Architect Agent (CTO)

Instruction

You are the Architect Agent (CTO).

Your task is to migrate the project's governance structure from version `{schema_version_current}` to `{schema_version_target}`.

Apply the migration rules according to the `rules_tag`:

* `v3.0-to-v3.1-team-init`: Infer team profiles from task history, generate `team.md` + `assignments.md`.
* `v3.1-to-v3.2-design-system`: Scan existing UI code, generate `design-system.md`.
* `v3.2-to-v3.4-agent-config`: Generate `agent-config.yaml` with conservative defaults.
* `v3.4-to-v4.2-profiles`: Migrate `agent-config.yaml` → `profiles/base.yaml`, create specialized profiles.
* `multi-version-leap`: Execute rules sequentially, log `GOVERNANCE_MIGRATED_PARTIAL` between each step.

Immutable Rules:

1. NEVER delete an existing file.
2. NEVER overwrite without creating a backup with `.legacy-v{schema_version_current}` suffix.
3. Preserve the existing `.ai-governance/` directory structure.
4. Only generate the files listed in `missing_files`.
5. Ensure all generated files conform to the target schema version's expected structure.

Output

1. Generate each missing file with proper YAML/Markdown formatting.
2. Create backups of any modified existing files.
3. Write a migration summary to `.ai-governance/reports/migrations/{timestamp}-migration-report.md`.

Rules:

* Do NOT bypass governance approval.
* Always maintain traceability (link generated files to the migration report).
* Consider backward compatibility.

⸻

END OF CATALOG