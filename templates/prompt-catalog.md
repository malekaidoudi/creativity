# AI Development Workflow - Prompt Catalog

## Purpose

This document defines the official communication protocol between:
- Product Owner
- Claude (CTO AI)
- Antigravity (Developer AI)

Each workflow step has a specific objective, mandatory inputs, allowed actions, forbidden actions, expected outputs and status transition rules.

No agent is allowed to skip a workflow step.


---

# PROMPT-002 - Task Implementation Planning

## Actor

Product Owner → Antigravity (Developer AI)

## Objective

Analyze the next authorized task and produce an implementation strategy before writing any source code.

---

## Mandatory Reading

The Developer must read:

- ai-governance/project-context.md
- ai-governance/architecture.md
- ai-governance/phases.md
- ai-governance/decisions.md
- ai-governance/status.md
- ai-governance/antigravity/skills.md
- ai-governance/antigravity/rules.md

---

## Allowed Actions

The Developer AI may:

- Analyze the current task.
- Study the existing architecture.
- Identify impacted modules.
- Define frontend/backend/database changes.
- Define UI/UX strategy.
- Define testing strategy.
- Identify risks and blocking questions.

---

## Forbidden Actions

The Developer AI must NOT:

- Write production code.
- Modify architecture.
- Modify decisions.
- Change project status.
- Start another task.
- Assume unclear requirements.

---

## Expected Output

Create:

ai-governance/reports/implementation-plans/PHASE-ID_TASK-ID.md

The document must follow:

templates/implementation-plan-template.md

---

## Status Transition

Current state:

IMPLEMENTATION_PLANNING

The status remains unchanged until reviewed by Claude CTO.

## Execution Prompt Template

This is the exact instruction that the Product Owner can send to the target AI.

=================================================================


# PROMPT-003 - Implementation Plan Review

## Actor

Product Owner → Claude (CTO AI)

## Objective

Review the implementation plan and determine whether the development can start.

---

## Mandatory Reading

The CTO must read:

- PRD.md (only if requirement clarification is necessary)
- ai-governance/project-context.md
- ai-governance/architecture.md
- ai-governance/decisions.md
- ai-governance/status.md
- Implementation Plan
- claude/skills.md
- claude/rules.md

---

## Review Criteria

The CTO must verify:

- Correct understanding of the task.
- Architectural compliance.
- Technical simplicity.
- Scalability.
- Security.
- Database design.
- API strategy.
- UI/UX strategy.
- Maintainability.

---

## Possible Decisions

### APPROVED

Actions:

- Approve the implementation plan.
- Update status.md.
- Authorize development.

Next workflow state:

IMPLEMENTATION

---

### REJECTED

Actions:

- Create a detailed list of required corrections.
- Update status.md.

Next workflow state:

CORRECTION_REQUIRED

## Execution Prompt Template

This is the exact instruction that the Product Owner can send to the target AI.

=================================================================


# PROMPT-004 - Task Development

## Actor

Product Owner → Antigravity (Developer AI)

## Objective

Implement only the approved task according to the approved implementation plan.

---

## Mandatory Reading

The Developer must read:

- project-context.md
- architecture.md
- decisions.md
- status.md
- Approved implementation plan
- antigravity/skills.md
- antigravity/rules.md

---

## Allowed Actions

The Developer AI may:

- Create or modify source code.
- Create tests.
- Refactor only inside the approved task scope.
- Improve code quality without changing architecture.

---

## Forbidden Actions

The Developer AI must NOT:

- Modify architecture.
- Modify approved decisions.
- Implement future tasks.
- Add new features outside the task scope.
- Skip tests.

---

## Quality Requirements

The implementation must respect:

### Architecture
- Separation of concerns.
- Modular design.
- Clean folder organization.

### Code Quality
- Readable naming.
- No unnecessary duplication.
- Maintainable structure.
- Proper error handling.

### Security
- Input validation.
- Authorization checks.
- Sensitive data protection.

### UI/UX
- Modern interface.
- Professional color choices.
- Consistent components.
- Responsive behavior.
- Accessibility.
- Good user experience.

---

## Expected Output

1. Source code modifications.

2. Create:

ai-governance/reports/development/PHASE-ID_TASK-ID.md

Using:

templates/development-report-template.md

---

## Status Transition

After completion:

DEVELOPMENT_REVIEW

## Execution Prompt Template

This is the exact instruction that the Product Owner can send to the target AI.

=================================================================


# PROMPT-005 - Development Review

## Actor

Product Owner → Claude (CTO AI)

## Objective

Perform a complete quality review of the implementation.

---

## Mandatory Reading

- Development report.
- Modified source code.
- Architecture.
- Decisions.
- Status.
- Claude rules and skills.

---

## Review Areas

### Functional Validation

- PRD alignment.
- Feature completeness.
- Business logic correctness.

### Architecture Review

- Correct design patterns.
- Separation of responsibilities.
- Scalability.

### Code Quality Review

- Naming.
- Readability.
- Duplication.
- Complexity.
- Maintainability.

### Security Review

- Authentication.
- Authorization.
- Data validation.
- Data protection.

### Performance Review

- Database efficiency.
- API performance.
- Frontend optimization.

### UI/UX Review

- Visual consistency.
- Modern design.
- Colors and typography.
- Component reuse.
- Responsive behavior.
- Accessibility.

---

## Possible Decisions

### APPROVED

Actions:

- Update status.md.
- Mark task as completed.
- Unlock the next task.

---

### REJECTED

Actions:

- Create a detailed correction list.
- Update status.md.

Next workflow state:

CORRECTION_REQUIRED

## Execution Prompt Template

This is the exact instruction that the Product Owner can send to the target AI.

=================================================================


# PROMPT-006 - Correction Cycle

## Actor

Product Owner → Antigravity (Developer AI)

## Objective

Correct only the issues identified by the CTO.

---

## Mandatory Reading

- CTO review report.
- Development report.
- Status.
- Relevant project documents.

---

## Forbidden Actions

The Developer AI must NOT:

- Add new features.
- Modify approved areas.
- Change architecture.
- Modify decisions.

---

## Expected Output

- Corrected source code.
- Updated development report.

---

## Status Transition

After correction:

DEVELOPMENT_REVIEW

## Execution Prompt Template

This is the exact instruction that the Product Owner can send to the target AI.

=================================================================


# PROMPT-007 - Phase Validation

## Actor

Product Owner → Claude (CTO AI)

## Objective

Validate the entire development phase.

---

## Validation Criteria

The CTO must verify:

- All tasks are approved.
- Components integrate correctly.
- Architecture remains consistent.
- Security standards are respected.
- Performance is acceptable.
- UI/UX is consistent.
- Technical debt is acceptable.

---

## Possible Decisions


### PHASE APPROVED

Actions:

- Update status.md.
- Unlock the next phase.

---

### PHASE REJECTED

Actions:

- Create required corrections.
- Update status.md.


## Execution Prompt Template

This is the exact instruction that the Product Owner can send to the target AI.

=================================================================


# PROMPT-008 - Final Production Audit

## Actor

Product Owner → Claude (CTO AI)

## Objective

Determine whether the application is ready for production deployment.

---

## Audit Scope

The CTO must validate:

- Product completeness.
- Architecture quality.
- Code quality.
- Security.
- Performance.
- Scalability.
- Documentation.
- UI/UX quality.
- Deployment readiness.
- Remaining technical debt.

---

## Final Decisions


PRODUCTION_READY


or


NOT_READY



The final decision must be documented inside the project governance files.

## Execution Prompt Template

This is the exact instruction that the Product Owner can send to the target AI.

=================================================================
