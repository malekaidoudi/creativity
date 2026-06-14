# Implementation Plan - TASK-04-01: Appointment Module Backend

## Goal Description
The objective of this task is to implement the Appointment Module Backend for the CabinetKinés application. This module provides complete CRUD operations for appointments, range-based calendar listings, validation against cabinet opening hours, validation against cabinet-defined session types, practitioner conflict prevention (double-booking protection), and recurring appointments scheduling. 

Additionally, this task cleans up the technical debt **DEBT-001** (which was logged in Phase 3 to support evolution note placeholder appointments) by restoring strict validation constraints for evolution note links.

---

## User Review Required

> [!IMPORTANT]
> **Practitioner Availability & Operating Hours**: Appointment times will be validated against the cabinet's `openingHours` JSON stored in the cabinet settings. If an appointment's duration crosses outside operating boundaries or lands on a closed day (e.g. Sunday), the API will return a `400 Bad Request` validation error.

> [!WARNING]
> **Double-Booking Protection**: To prevent clinical errors, conflict detection will be enforced. The backend will reject any attempt to schedule overlapping appointments for the same practitioner, throwing a `400 Bad Request` conflict error.

> [!NOTE]
> **Recurring Appointments Transaction**: Recurring appointments will share a single `recurrenceGroupId`. The creation of all instances (e.g., weekly sessions for 6 weeks) will run inside a database transaction (`$transaction`). If any single instance fails availability checks or triggers a conflict, the entire batch rolls back to keep states consistent.

---

## Proposed Changes

### Appointments Module Setup

#### [NEW] [create-appointment.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/appointments/dto/create-appointment.dto.ts)
- Inputs: `patientId` (UUID), `practitionerId` (UUID), `startTime` (ISO DateTime), `endTime` (ISO DateTime), `sessionType` (string), `notes` (string, optional).
- Recurrence optional parameters: `recurrenceFrequency` ('weekly' | 'none'), `recurrenceCount` (number, max 12), `recurrenceDays` (string array, e.g. `['monday', 'wednesday']`).

#### [NEW] [update-appointment.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/appointments/dto/update-appointment.dto.ts)
- Allows editing times, session types, notes, and updating statuses (`SCHEDULED`, `CONFIRMED`, `WAITING`, `PRESENT`, `ABSENT`, `CANCELLED`).

#### [NEW] [query-appointment.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/appointments/dto/query-appointment.dto.ts)
- Optional pagination/sorting fields.
- Query parameters: `patientId` (UUID), `practitionerId` (UUID), `startDate` (ISO Date), `endDate` (ISO Date) for calendar listings.

#### [NEW] [appointments.service.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/appointments/appointments.service.ts)
- Implements CRUD operations scoped under tenant `cabinetId` isolation:
  - `create`:
    - Validates patient and practitioner exist in the cabinet.
    - Validates `sessionType` matches one of the cabinet's configured `sessionTypes` (price/duration).
    - Checks operating hours availability on target day.
    - Runs overlapping time checks for target practitioner.
    - If recurrence parameters are defined, loops dates, verifies all slots, and executes creation inside transaction blocks.
  - `findAll`: Returns appointments matched to date range filters.
  - `findOne`: Returns single appointment details.
  - `update`: Updates details and prevents conflicts.
  - `remove`: Deletes appointments.

#### [NEW] [appointments.controller.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/appointments/appointments.controller.ts)
- Mounts routes under `/appointments` prefix protected via `JwtAuthGuard` and `RolesGuard` (accessible by both `PRATICIEN` and `SECRETAIRE` roles).

#### [NEW] [appointments.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/appointments/appointments.module.ts)
- Registers service, controller, and exports the module.

---

### Technical Debt Cleanup (DEBT-001)

#### [MODIFY] [create-evolution.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/evolutions/dto/create-evolution.dto.ts)
- Restores `appointmentId` to be strictly required (removes `@IsOptional()`), ensuring notes are always mapped to actual scheduled appointments.

#### [MODIFY] [evolutions.service.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/evolutions/evolutions.service.ts)
- Removes the fallback placeholder auto-appointment insertion logic. If `appointmentId` is invalid or missing, it will return a validation or `404 Not Found` error.

---

### Application Bootstrapper

#### [MODIFY] [app.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/app.module.ts)
- Imports and registers `AppointmentsModule`.

---

## Verification Plan

### Automated Tests
- Create unit specs at `src/appointments/appointments.service.spec.ts` testing CRUD, operating hours validation, conflict overlaps, and recurrence counts.
- Create integration E2E tests at `test/appointments.e2e-spec.ts` testing route rules, validation schemas, transactions, and role guard access.
- Restore the original E2E specs in `test/evolutions.e2e-spec.ts` and `evolutions.service.spec.ts` to verify they assert `appointmentId` validations.
- Run complete test suites:
  ```bash
  npx pnpm --filter @cabinet-kines/api test src/appointments
  npx pnpm --filter @cabinet-kines/api test src/evolutions
  npx pnpm --filter @cabinet-kines/api test:e2e test/appointments.e2e-spec.ts
  npx pnpm --filter @cabinet-kines/api test:e2e test/evolutions.e2e-spec.ts
  ```

### Manual Verification
- Seed database to populate cabinet opening hours and session types.
- Trigger requests using HTTP client or Postman to test overlap rejection, closed hours boundaries, and recurring transactions.
