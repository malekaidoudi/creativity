# Implementation Plan - TASK-03-04: Patient Detail Frontend

## Goal Description
The objective of this task is to implement the Patient Detail page for the CabinetKinés React application. Accessible via the path `/patients/:id`, this page serves as the focal point for managing individual patients. It displays comprehensive administrative data, supports editing, includes clinical information for practitioners, showcases an evolution notes timeline, and allows practitioners to perform patient deletions.

The frontend component will support:
1. **Administrative Data Card**: Renders patient profile parameters (name, birthdate, contact details, address, profession, CNAM fields). Contains a "Modifier" button that opens an edit modal.
2. **Clinical Evaluation Card (PRATICIEN only)**: Shows clinical details (anamnesis, pain scale, initial mobility diagnostic). Completely hidden from secretary accounts.
3. **Evolution Notes Timeline (PRATICIEN only)**: Chronologically lists the history of clinical evolution logs. Omitted for secretary accounts.
4. **Interactive Editing**: Uses a Zod-validated update form inside a modal (reusing fields and validators from the creation form) to allow real-time modifications.
5. **Safe Patient Deletion (PRATICIEN only)**: Destructive action button requiring secondary confirmation modal. Omitted for secretary accounts.
6. **Navigation Routing**: Back-link returning to the patient list view `/patients`.

---

## User Review Required

> [!IMPORTANT]
> **Secretary Constraints**: In accordance with role permissions, Secretary (`SECRETAIRE`) users will only view administrative data and have access to the editing modal (excluding medical fields). They will be barred from viewing the medical evaluation card, the evolution notes history, and the patient deletion button.

> [!WARNING]
> **Destructive Action Protection**: Patient deletion is irreversible and will delete associated history. The delete action triggers a dedicated overlay modal requesting a typed text confirmation (e.g., confirming the action or clicking a primary confirmation button) to avoid accidental click-throughs.

---

## Open Questions

> [!NOTE]
> **Q: Should the evolution notes timeline contain creation and deletion buttons in this phase?**
> *Recommendation*: No. Creation, update, and deletion of individual evolution notes will be implemented as part of `TASK-03-05` (Evolution Notes Frontend). In `TASK-03-04`, the timeline container will remain read-only, displaying existing logs fetched from the database.

---

## Proposed Changes

### Evolution Types

#### [NEW] [evolution.ts](file:///Volumes/Data/Works/creatvité/apps/web/src/types/evolution.ts)
- Declares typescript interface structures for evolution notes, matching backend Prisma properties:
  - `Evolution` data model (id, patientId, cabinetId, appointmentId, objectives, exercises, notes, painLevel, dates).

---

### API Services

#### [NEW] [evolution.service.ts](file:///Volumes/Data/Works/creatvité/apps/web/src/services/evolution.service.ts)
- Integrates client wrappers communicating with evolution endpoints:
  - `getEvolutions(patientId)`: Lists notes for a patient.
  - CRUD operations stubbed for next task (`create`, `update`, `delete`).

---

### Patient Pages & Components

#### [NEW] [patient-detail-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/patients/patient-detail-page.tsx)
- Implements the detailed view component:
  - **Header Controls**: "Retour" navigation button, patient title status, and "Supprimer le patient" action (restricted to practitioners).
  * **Administrative Panel**: Renders client data alongside an "Editer" button.
  * **Edit Patient Modal Form**: Renders the Zod-validated update schema in a popup. Secretarial accounts will not see clinical parameters (anamnesis, painScale, mobility) inside this edit form.
  * **Medical Evaluation Panel (Practitioners only)**: Displays clinical diagnostic parameters.
  * **Evolution Notes Timeline (Practitioners only)**: Renders a linear timeline of history logs, featuring pain scale levels and date indicators.
  * **Confirm Delete Modal**: Double-confirmation popup safeguarding patient deletion.

---

### Application Entry Modules

#### [MODIFY] [App.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/App.tsx)
- Imports `PatientDetailPage`.
- Configures route `/patients/:id` protected under `<ProtectedRoute>`.

---

## Verification Plan

### Automated Tests
- Run compiler validation to verify 0 build issues:
  ```bash
  npx pnpm --filter @cabinet-kines/web run build
  ```
- Run ESLint checks to verify 0 quality issues:
  ```bash
  npx pnpm --filter @cabinet-kines/web run lint
  ```

### Manual Verification
- Log in as a Practitioner (`anis@kine.tn`), select a patient from the list, and verify:
  - Complete administrative details and medical sections are visible.
  - Evolution logs timeline renders existing records.
  - Editing allows changing clinical info.
  - Deleting shows a confirmation prompt and successfully redirects to `/patients`.
- Log in as a Secretary (`cyrine@kine.tn`), select a patient, and verify:
  - Medical section, evolution timeline, and "Supprimer" button are hidden.
  - Editing modal is accessible but excludes clinical parameters.
