# Implementation Plan - TASK-04-05: Recurring Appointments

This document outlines the architecture, backend query/transaction modifications, frontend modal components, visual indicators, detail page integrations, and testing plans for managing and editing weekly recurring appointment series.

## Goal Description

Provide a complete UI/UX interface for managing recurring appointment series. While the system currently allows creating a series, users need to edit and delete occurrences (single vs series) and visually recognize recurring items in the workspace.
Key components include:
1. **Backend Batch Operations Support**: Extend `PATCH` and `DELETE` endpoints to process series operations atomically.
2. **Visual Indicators**: Render repeat/series badges next to recurring patient items in the week and month calendar grids.
3. **Detail Page Series Timeline**: Retrieve and render all instances in the series matching a `recurrenceGroupId`, allowing navigation between occurrences.
4. **Reschedule / Deletion Series Prompt**: Modal overlays prompting users to select "Cette occurrence uniquement" vs "Toute la série" when editing or cancelling recurring appointments.

---

## User Review Required

> [!IMPORTANT]
> **Transactional Batch Series Rescheduling**
> Editing an entire series (updating start/end times) shifts all future occurrences in the series by the target time offset. The backend will validate each shifted slot against cabinet operating hours and practitioner overlaps inside a single database transaction. If any shifted slot violates conflict rules, the entire series edit fails and returns a validation alert, protecting the calendar from partial rescheduling failures.

---

## Open Questions

* No open questions at this time.

---

## Proposed Changes

### 1. Backend API & DTO Extensions

#### [MODIFY] [query-appointment.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/appointments/dto/query-appointment.dto.ts)
- Add optional filter validation property `recurrenceGroupId?: string` to retrieve other members of a series.

#### [MODIFY] [appointments.controller.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/appointments/appointments.controller.ts)
- Bind optional `@Query('changeSeries') changeSeries?: string` query flag to `update` (PATCH) and `remove` (DELETE) request parameters.

#### [MODIFY] [appointments.service.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/appointments/appointments.service.ts)
- **Range Queries (`findAll`)**: Filter by `recurrenceGroupId` if provided.
- **Series Updates (`update`)**:
  - If `changeSeries === 'true'` and the target record has a `recurrenceGroupId`:
    - Fetch all future appointments in the series (where `startTime >= target.startTime`).
    - Calculate the time shift offset and duration adjustment from the DTO payload.
    - Inside a `$transaction`, validate and update each occurrence:
      - Shift `startTime` and `endTime` matching the target offset.
      - Enforce operating hours checks.
      - Check conflicts excluding all series IDs (preventing false self-overlap triggers).
- **Series Deletions (`remove`)**:
  - If `changeSeries === 'true'` and target has a `recurrenceGroupId`, delete all future series appointments. Otherwise, delete only the target row.

#### [MODIFY] [appointments.service.spec.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/appointments/appointments.service.spec.ts)
- Add unit specs testing single vs series updates and deletions.

#### [MODIFY] [appointments.e2e-spec.ts](file:///Volumes/Data/Works/creatvité/apps/api/test/appointments.e2e-spec.ts)
- Add E2E tests validating the query query parameter filters.

---

### 2. Frontend Services & Types

#### [MODIFY] [appointment.service.ts](file:///Volumes/Data/Works/creatvité/apps/web/src/services/appointment.service.ts)
- Update `getAppointments` parameters to support `recurrenceGroupId?: string`.
- Update `updateAppointment` and `deleteAppointment` parameters to support the optional query parameter `{ changeSeries?: boolean }`.

---

### 3. Calendar View Page & Popover

#### [MODIFY] [calendar-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/calendar/calendar-page.tsx)
- **Visual badging**: Import `RefreshCw` from `lucide-react`. Inside Week View cards and Month View pills, render a small `RefreshCw` icon next to the patient's name if `appt.recurrenceGroupId` is present.
- **Drag-and-Drop Series Handling**: For simplicty, manual card dragging rescheduling will always target the **single occurrence** being dragged. Explicit series rescheduling is executed inside the edit details modal.

---

### 4. Scheduler Modal Overlay

#### [MODIFY] [appointment-modal.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/calendar/appointment-modal.tsx)
- State variable: `showSeriesPrompt: 'update' | 'delete' | null`.
- On click "Mettre à jour" or "Supprimer", if editing a card with a `recurrenceGroupId`, open an overlay layout prompt:
  - Header: `"Série récurrente détectée"` (Recurring series detected).
  - Choice Buttons:
    - `"Modifier uniquement ce rendez-vous"` / `"Supprimer cette occurrence"` (triggers single occurrence request).
    - `"Modifier toute la série"` / `"Supprimer toute la série"` (triggers request with `changeSeries: true`).
    - `"Annuler"` (returns to edit form).

---

### 5. Detail Page Timeline View

#### [MODIFY] [appointment-detail-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/appointments/appointment-detail-page.tsx)
- **Data Load**: If the fetched appointment has a `recurrenceGroupId`, query other series items:
  `appointmentService.getAppointments({ recurrenceGroupId: appt.recurrenceGroupId })`
  and store the list in `seriesOccurrences`.
- **UI Card Section**: Render a dashboard panel listing occurrences:
  - Display list order by start time.
  - Render status badges and time strings.
  - Bold highlight the current active detail page item.
  - Render each item as a clickable `<Link>` to easily jump between dates in the series.
- **Workflow Transitions**:
  - If the user clicks `"Annuler le rendez-vous"`, display a dropdown/overlay prompt to cancel either this single instance or the whole future series.

---

## Verification Plan

### Automated Tests
Run full NestJS integration tests and verify web compiles cleanly:
```bash
# Backend Test Suites
npx pnpm --filter @cabinet-kines/api test src/appointments
npx pnpm --filter @cabinet-kines/api test:e2e test/appointments.e2e-spec.ts

# Frontend Build checks
npx pnpm --filter @cabinet-kines/web run build
npx pnpm --filter @cabinet-kines/web run lint
```

### Manual Verification
1. **Recurring Badges**: Open the calendar, verify that newly created recurring slots carry a series repeat indicator (`RefreshCw`).
2. **Details Navigation**: Navigate to a detail page of a recurring series card, verify that a sidebar timeline lists other dates in the series and links work.
3. **Series Deletion**: Click "Supprimer" on a modal card, select "Toute la série", and verify that all matching occurrences disappear from the calendar view.
4. **Series Move**: Shift the time parameters of a card, select "Toute la série", verify that all subsequent dates in the series are successfully moved, and confirm any conflict rejects the batch.
