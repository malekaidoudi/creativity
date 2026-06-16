# Implementation Plan - TASK-06-05: Final Integration Testing

This document outlines the strategy and test protocol for **TASK-06-05: Final Integration Testing**. As the final task of Phase 6, this plan defines how we will verify the entire integrated application, ensuring that layout refinements, theme toggle behaviors, loading skeletons, error handlers, and French translations function seamlessly across core modules (Authentication, Patients, Calendar, and Billing).

---

## Goal Description

We will perform a comprehensive integration review of the CabinetKinés SaaS platform. Since we have implemented multiple high-impact UX, theme, and localization updates throughout Phase 6, we must verify that:
1. **End-to-End Workflows** run continuously without errors (Auth $\rightarrow$ Cabinet Settings $\rightarrow$ Patients Registry $\rightarrow$ Calendar Appointments $\rightarrow$ Payments & Invoicing).
2. **Cross-Module Integrations** are correctly synchronized (e.g., calendar session pricing matches cabinet settings, payment recordings dynamically update patient reliquat balances and financial dashboards).
3. **Role-Based Access Controls (RBAC)** are strictly enforced both on the client UI and the server API (restricting secretaries from medical data, cabinet updates, and team management).
4. **Resilience & Fault Tolerance** function as expected (Axios GET retry interceptor runs under network issues, and global React Error Boundary prevents application-wide crashes).
5. **Polished visual styling & French localization** display consistently under both Light and Dark themes, conforming to accessibility standards.

---

## User Review Required

> [!IMPORTANT]
> **Verification Approach: Browser Subagent Orchestration**
> We will use the autonomous `browser_subagent` tool to execute the defined visual and behavioral test protocols, capture page screenshots, and compile a verified integration testing report. This will simulate real user actions (both as `PRATICIEN` and `SECRETAIRE`) and verify interactive operations like theme toggling, form validations, and tab navigation.

---

## Open Questions

> [!NOTE]
> **Data Cleanliness & Seeding**
> Before executing integration verification, we plan to reseed the local test database to ensure a clean slate of consistent mock records. We will run `npx pnpm --filter @cabinet-kines/api run prisma:migrate` followed by `prisma:seed` to establish reliable state benchmarks.

---

## Proposed Test Protocols

We will execute verification across 7 distinct dimensions:

### 1. End-to-End Workflow Verification
- **Scenario**: Register a new cabinet, login with practitioner credentials, navigate settings, register a new patient, schedule single and recurring calendar slots, process a quick payment, and inspect the billing journal.
- **Goal**: Confirm database mutations propagate cleanly and client state stays synchronized.

### 2. Cross-Module Integration & Data Consistency
- **Scenario**: 
  1. Add a custom session type (e.g., "Rééducation Neurologique" at `45,000 DT`) in Cabinet Settings, then open the calendar modal and verify the session type appears with the correct price and duration prefilled.
  2. Log a payment for a patient's appointment and verify:
     - The patient's remaining balance (`Reliquat` = `Total Dû - Total Réglé`) is computed and badged correctly in their profile.
     - The financial charts (SVG trend bars, donut breakdown) on the Billing Dashboard dynamically update.

### 3. Role-Based Access Validation
- **Scenario**: 
  1. Log in as a Secretary (`SECRETAIRE`) and attempt to visit `/settings/users`. Verify a `403 Forbidden` panel is rendered.
  2. Inspect a patient's detail page as a Secretary. Verify the "Anamnèse" and "Évaluations Initiales" clinical components are masked/hidden, and no evolution note list is accessible.
  3. Attempt to update Cabinet opening hours as a Secretary. Verify settings fields are disabled and the save action is omitted.

### 4. Resilience & Error Handling Checks
- **Scenario**:
  1. Force an API route to fail or simulate offline states to verify the Axios GET retry interceptor triggers 3 attempts with exponential backoff before failing.
  2. Intentionally inject a rendering throw (e.g., passing invalid data structures) to confirm the React `<ErrorBoundary>` catches the crash, renders a glassmorphic French diagnostic error screen, and offers a "Reload" control.
  3. Verify pulsing `<TableSkeleton>` placeholders appear during slow network mock queries.

### 5. Theme System & Visual Regressions
- **Scenario**: Toggle light/dark modes across all pages (Dashboard, Agenda, Patients List, Patient Detail, Billing Journal, Settings).
- **Goal**: Verify background and border transitions take exactly 300ms, text elements maintain high contrast against backgrounds, and charts display visible legend lines.

### 6. Full French UI & Formatting Audit
- **Scenario**: Scrutinize labels, form error diagnostics, placeholding texts, and tooltips.
- **Goal**: Zero English strings in the DOM. Dinars display as `XX,XXX DT` or `XX,XXX TND`, dates follow `dd/MM/yyyy`, times follow `HH:mm`, and headers pluralize grammatically (e.g., `0 patient`, `1 patient`, `2 patients`).

### 7. Accessibility (A11y) Verification
- **Scenario**: Audit screen-reader elements using browser tools.
- **Goal**: Verify action buttons (such as edit, delete, add icons) carry descriptive French `aria-label` tags.

---

## Verification Plan

### Automated Test Suites
Run the existing automated unit and E2E suites to confirm regressions are zero:
```bash
# Backend unit and integration specs
npx pnpm --filter @cabinet-kines/api test
npx pnpm --filter @cabinet-kines/api test:e2e

# Frontend unit and setup specs
npx pnpm --filter @cabinet-kines/web run test
```

### Manual & Browser Integration Verification
1. Run the database migration and reseeding script.
2. Launch the frontend and backend servers.
3. Delegate the browser subagent to execute the test protocol steps, reporting on layout visual checks and workflow continuity.
4. Document the testing outcome and save visual validation logs inside the final development review.
