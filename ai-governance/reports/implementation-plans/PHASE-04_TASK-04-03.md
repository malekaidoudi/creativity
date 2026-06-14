# Implementation Plan - TASK-04-03: Appointment Management Frontend

This document outlines the frontend design, routing configurations, and interactive workflows for managing scheduled sessions, tracking patient arrivals, executing status transitions, and completing appointments.

## Goal Description

Provide a streamlined interface for practitioners and secretaries to manage active appointment lifecycles. Rather than just editing records, users will interact with real-time status transitions reflecting clinic operations:
1. **Interactive Status Workflows**:
   - `SCHEDULED` (Planifié) → `CONFIRMED` (Confirmé) → `WAITING` (En attente) → `PRESENT` (Présent) → Completed (link to evolution note) / `ABSENT` (Absent).
2. **Dedicated Detail Page (`/appointments/:id`)**: Comprehensive view showing patient profiles, session details, status history logs, and administrative controls.
3. **Calendar Card Quick Actions**: Inline action triggers on calendar cards for rapid, single-click updates (e.g. marking arrival or absence).
4. **Integration with Evolution Notes**: Direct routing from a completed/present session to the patient's timeline with the appointment pre-filled to write the clinical note.

---

## User Review Required

> [!IMPORTANT]
> **Operational Status Transition Rules**
> Status changes will guide the clinic's workflow:
> - **Patient Arrival**: Changing status to `WAITING` moves the patient to the "Waiting Room" list.
> - **Session Start**: Changing status to `PRESENT` opens the active clinical timer/session view.
> - **Marking Absent**: Changes status to `ABSENT` (used for billing analytics).
> - **Cancellation**: Changes status to `CANCELLED` (frees up the practitioner slot).

> [!TIP]
> **Frictionless Note Writing Flow**
> When marking a session as `PRESENT` (or completing it), the UI will display a prominent button "Rédiger la note d'évolution". Clicking this redirects the practitioner to the patient's record page and opens the Evolution modal with the current `appointmentId` pre-filled.

---

## Open Questions

* No open questions at this time.

---

## Proposed Changes

### 1. New Views & Components

#### [NEW] [appointment-detail-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/appointments/appointment-detail-page.tsx)
- Dedicated administrative page registered under `/appointments/:id`.
- **Layout Panels**:
  - **Patient Card**: Displays name, birthdate, phone, email, and a shortcut link to the Patient Profile Page (`/patients/:id`).
  - **Practitioner Card**: Displays practitioner details.
  - **Appointment Details**: Time slot, configured session type, price, and scheduling notes.
  - **Workflow Actions Panel**: Buttons mapping state transitions in French:
    - `"Confirmer le RDV"` (SCHEDULED → CONFIRMED)
    - `"Signaler l'arrivée (Salle d'attente)"` (CONFIRMED → WAITING)
    - `"Démarrer la séance"` (WAITING → PRESENT)
    - `"Patient absent"` (→ ABSENT)
    - `"Annuler le rendez-vous"` (→ CANCELLED)
    - `"Rédiger la note d'évolution"` (Available when status is `PRESENT` or `CONFIRMED`, redirects to Patient Profile and pre-fills note).
- Includes error displays and loading spinners.

#### [NEW] [card-popover.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/calendar/card-popover.tsx)
- Floating popup menu that renders upon clicking an appointment card in the calendar week/month view.
- Provides quick action shortcuts:
  - `"Voir les détails"` (redirects to `/appointments/:id`)
  - `"Marquer comme Arrivé"` (WAITING)
  - `"Démarrer la séance"` (PRESENT)
  - `"Marquer Absent"` (ABSENT)
  - `"Modifier"` (opens the full edit modal dialog)

---

### 2. Layout & Calendar Integrations

#### [MODIFY] [calendar-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/calendar/calendar-page.tsx)
- Replace direct modal opening on appointment click with trigger bound to the new `CardPopover` menu.
- Refresh calendar data immediately upon quick action submissions to keep visual states up to date.

#### [MODIFY] [App.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/App.tsx)
- Import and register `/appointments/:id` route as a protected route.

---

## Verification Plan

### Automated Checks
Ensure frontend builds and type-checks successfully:
```bash
npx pnpm --filter @cabinet-kines/web run build
npx pnpm --filter @cabinet-kines/web run lint
```

### Manual Verification
1. **Details Route**: Navigate to `/appointments/:id` and check that all elements load.
2. **Transition Loops**: Execute the lifecycle buttons (`Planifié` → `Confirmé` → `En attente` → `Présent`) and verify status badges updates.
3. **Quick Menu**: Click an appointment card in the week view, check if the popover appears, click "Marquer comme Arrivé", and verify card color changes to yellow.
4. **Note Link Redirect**: Click "Rédiger la note d'évolution" from details, check redirect, and check if the evolution form opens automatically with this appointment ID.
