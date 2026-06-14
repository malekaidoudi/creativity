# Implementation Plan - TASK-03-05: Evolution Notes Frontend

## Goal Description
The objective of this task is to implement the Evolution Notes interface within the patient detailed record view (`/patients/:id`). This will enable practitioners (`PRATICIEN`) to manage clinical progress notes directly from the patient's chronological timeline.

The frontend features will include:
1. **Add Note Button & Modal**: Practitioner-only trigger opening a modal form to record a new session's details.
2. **Edit Note Controls**: Modifies objectives, exercises, pain scale, and observation parameters.
3. **Delete note action**: Destructive trigger requiring double-confirmation.
4. **Pain level visual rating**: Form slider/numeric input capturing pain scales from 0 to 10.
5. **Timeline Integration**: Real-time refreshing of the chronological timeline upon additions, updates, or deletions.

---

## User Review Required

> [!IMPORTANT]
> **Database Appointment Requirement**: The NestJS backend `EvolutionsService` currently requires a valid `appointmentId` to create an evolution note and verifies its existence in the database. Because the application currently lacks an active Appointments management system or API endpoint to query them, we propose modifying the backend `EvolutionsService` to dynamically create a default/mock appointment record if `appointmentId` is omitted from the request payload.

> [!WARNING]
> **Practitioner Only Validation**: Evolution notes CRUD operations are strictly restricted to `PRATICIEN` users. All buttons, modal forms, and deletion confirmation dialogs must be hidden from `SECRETAIRE` users. If a secretary attempts to send a write payload, the backend will return a `403 Forbidden` response.

---

## Open Questions

> [!NOTE]
> **Q: Should the edit modal use a slide-out drawer or a center dialog?**
> *Recommendation*: We will reuse the workspace's default `<Dialog>` component to create and update evolution notes, matching the visual patterns of patient creation/edit modals.

---

## Proposed Changes

### Backend - Evolutions Module (Optional but Recommended)

#### [MODIFY] [create-evolution.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/evolutions/dto/create-evolution.dto.ts)
- Marks `appointmentId` as `@IsOptional()` to allow the frontend to submit notes without managing appointment states directly.

#### [MODIFY] [evolutions.service.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/evolutions/evolutions.service.ts)
- Modifies the `create` method: if `appointmentId` is missing, dynamically inserts a placeholder `Appointment` record for the patient and cabinet, and assigns its ID to the evolution note.

---

### Patient Pages & Components

#### [MODIFY] [patient-detail-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/patients/patient-detail-page.tsx)
- Updates the timeline interface to add clinical editing tools for `PRATICIEN` users:
  - Adds an **"Ajouter une note d'évolution"** button to the timeline header.
  - Adds **"Modifier"** and **"Supprimer"** options to individual timeline cards.
  - Integrates a **Note Form Modal** (`Dialog`) backed by a Zod schema validating input parameters.
  - Wires form inputs: `painLevel` (0-10), `objectives` (Objectifs), `exercises` (Exercices), and `notes` (Observations).
  - Wires **Confirm Delete Note Dialog** requiring standard confirmation to remove notes.
  - Calls service methods (`createEvolution`, `updateEvolution`, `deleteEvolution`) and triggers a listing refresh after transactions.

---

## Verification Plan

### Automated Tests
- Run NestJS unit and E2E test suites to verify no breaking changes:
  ```bash
  npx pnpm --filter @cabinet-kines/api test src/evolutions
  npx pnpm --filter @cabinet-kines/api test:e2e test/evolutions.e2e-spec.ts
  ```
- Run React web compiler and ESLint validation:
  ```bash
  npx pnpm --filter @cabinet-kines/web run build
  npx pnpm --filter @cabinet-kines/web run lint
  ```

### Manual Verification
- Log in as a Practitioner (`anis@kine.tn`), select a patient, and verify:
  - Clicking "Ajouter une note d'évolution" opens the modal.
  - Submitting a note renders it immediately on the chronological timeline.
  - Editing updates fields successfully.
  - Deleting notes works after confirmation.
- Log in as a Secretary (`cyrine@kine.tn`), and verify that all evolution note controls (create, edit, delete) are completely hidden.
