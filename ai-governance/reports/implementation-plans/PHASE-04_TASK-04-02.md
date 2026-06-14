# Implementation Plan - TASK-04-02: Calendar View Frontend

This document outlines the design, component structures, API integration, and validation strategies for implementing the Calendar and Appointment Scheduling Frontend for the CabinetKinés application.

## Goal Description

Provide a premium, highly responsive calendar interface for practitioners (`PRATICIEN`) and secretaries (`SECRETAIRE`) to schedule, view, filter, and manage appointments. The page will offer:
1. **Interactive Weekly/Monthly Grids**: A Google Calendar-style week view with hourly columns and a traditional month view.
2. **Practitioner Filtering**: Filter schedules by specific staff members.
3. **Seamless Scheduling Integration**: Click-to-create scheduling triggers on empty cells/slots.
4. **Zod Validation Modals**: Dialog popups for creating single/recurring series and modifying existing reservations.

---

## User Review Required

> [!IMPORTANT]
> **Weekly Recurrence UI & Transactions**
> Recurring appointments will be scheduled in batches of up to 12 weeks. If any slot in the series conflicts with a practitioner's calendar or falls outside operating hours, the API will reject the entire batch. The UI must clearly explain this "all-or-nothing" rule to avoid user confusion.

> [!NOTE]
> **Visual Status Coding**
> Appointments will be color-coded based on status:
> - `SCHEDULED` (Planifié) → Sleek Blue HSL theme
> - `CONFIRMED` (Confirmé) → Emerald Green HSL theme
> - `CANCELLED` (Annulé) → Muted Slate/Gray theme

---

## Open Questions

* No open questions at this time.

---

## Proposed Changes

### 1. Types & Data Layer

#### [NEW] [appointment.ts](file:///Volumes/Data/Works/creatvité/apps/web/src/types/appointment.ts)
- Define `AppointmentStatus` as `'SCHEDULED' | 'CONFIRMED' | 'CANCELLED'`.
- Define `Appointment` interface mapping the API schema, including populated `patient` and `practitioner` relations.
- Define `CreateAppointmentPayload` and `UpdateAppointmentPayload` shapes.

#### [NEW] [appointment.service.ts](file:///Volumes/Data/Works/creatvité/apps/web/src/services/appointment.service.ts)
- Implement `appointmentService` utilizing the core `api` Axios wrapper:
  - `getAppointments(params)`: GET `/appointments` with date range and practitioner filters.
  - `createAppointment(payload)`: POST `/appointments`.
  - `updateAppointment(id, payload)`: PATCH `/appointments/:id`.
  - `deleteAppointment(id)`: DELETE `/appointments/:id`.

---

### 2. UI Primitives & Modals

#### [NEW] [appointment-modal.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/calendar/appointment-modal.tsx)
- Responsive dialog for scheduling and editing.
- **Form Fields**:
  - **Patient Selection**: Searchable input with autocomplete list of patients (loading names using `patientService.getPatients`).
  - **Practitioner Selection**: Dropdown list of users (`PRATICIEN` role).
  - **Dates & Times**: Inputs for date, start time, and end time.
  - **Session Type**: Dropdown populated from Cabinet Settings, automatically adjusting the end time duration field when changed.
  - **Notes**: Text description field.
  - **Recurrence Controls**: Checkbox to toggle weekly recurrence options:
    - `recurrenceCount` (number input between 1 and 12).
- **Edit Features**: Displays deletion controls and status selectors when editing. Handles validation errors returned by the server (conflicts, outside hours) and renders clear alerts.

---

### 3. Calendar Grids & Layouts

#### [NEW] [calendar-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/calendar/calendar-page.tsx)
- Core workspace view incorporating navigation controls:
  - Month/Week toggle tabs.
  - Practitioner selector dropdown (filtering the grid).
  - Next, Previous, and Today navigation.
- **Views**:
  - **Week View**:
    - Time rows from 08:00 to 19:00 (matching opening hours).
    - Grid columns for Monday to Saturday.
    - Absolute-positioned cards representing appointments, calculating `top` and `height` properties based on start time and duration to present a native timeline layout.
    - Hover states on empty slots indicating click-to-schedule trigger.
  - **Month View**:
    - 35/42-cell layout of calendar days.
    - Displays small appointment indicator pills inside cells.
    - Highlights current day and handles click triggers to create or view details.

---

### 4. Routing Integration

#### [MODIFY] [App.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/App.tsx)
- Import and register the new `/calendar` protected route mapping to `CalendarPage`.
- Update the "Agenda & Rendez-vous" card in `DashboardHome` to Link to `/calendar`.

---

## Verification Plan

### Automated Build Checks
Validate that the web application builds successfully and contains no TypeScript or lint warnings:
```bash
npx pnpm --filter @cabinet-kines/web run build
npx pnpm --filter @cabinet-kines/web run lint
```

### Manual Verification
1. **Practitioner Filter**: Select different practitioners and verify only their scheduled appointments are visualized in the grid.
2. **Scheduling Validations**:
   - Try to schedule a conflict or outside cabinet hours, confirming the validation error is caught and shown.
   - Schedule a weekly series, checking that the recurring slots are populated on the grid.
3. **Status Transitions**: Edit an appointment to change it from "Planifié" to "Confirmé", verifying that the color indicator updates immediately.
