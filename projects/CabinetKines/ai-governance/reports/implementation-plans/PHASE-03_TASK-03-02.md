# Implementation Plan - TASK-03-02: Evolution Notes Backend

## Goal Description
The objective of this task is to implement the Evolution Notes backend service, validation DTOs, controller endpoints, and role-based access restrictions for tracking clinical patient progress.

This module will support:
1. **Multi-tenant Isolation**: All evolution notes must be strictly scoped by the active tenant `cabinetId` from JWT credentials.
2. **Access Control Matrix**: Restrict all access (read, write, delete) strictly to `PRATICIEN` users. Users with the `SECRETAIRE` role are blocked from reading or writing evolution notes (returning a `403 Forbidden` response).
3. **Structured Clinical Fields**: Validates pain levels (integer between 0 and 10) and handles optional text entries for exercises, objectives, and progress notes.
4. **Relational Constraints**: Enforces that evolution notes link to existing patients and appointments belonging to the same cabinet.

---

## User Review Required

> [!IMPORTANT]
> **Complete Role Block for Secretaries**: Because evolution notes contain sensitive clinical information (such as progress notes, pain level scales, and rehabilitation exercises), the entire `/patients/:patientId/evolutions` controller will be decorated with `@Roles(Role.PRATICIEN)`. Consequently, secretaries are blocked from all endpoints (returning `403 Forbidden`).

> [!WARNING]
> **Referential Integrity**: When creating an evolution note, we will verify that the referenced `patientId` and `appointmentId` both exist and belong to the requester's active cabinet.

---

## Open Questions

> [!NOTE]
> **Q: Should the pain level scale support half-points or deciles?**
> *Recommendation*: We will validate `painLevel` as an integer between 0 and 10 (`@IsInt()`, `@Min(0)`, `@Max(10)`). If support for fractional pain scores is needed, we can change the type to `@IsNumber()`.

---

## Proposed Changes

### Evolutions DTOs

#### [NEW] [create-evolution.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/evolutions/dto/create-evolution.dto.ts)
- Fields:
  - `appointmentId` (UUID string)
  - `date` (optional ISO date string representing the session date, defaults to current time or appointment date)
  - `objectives` (optional string)
  - `exercises` (optional string)
  - `notes` (optional string)
  - `painLevel` (optional integer between 0 and 10)

#### [NEW] [update-evolution.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/evolutions/dto/update-evolution.dto.ts)
- Optional fields matching `CreateEvolutionDto` (excluding `appointmentId` which remains immutable).

---

### Evolutions Module

#### [NEW] [evolutions.service.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/evolutions/evolutions.service.ts)
- Scopes queries by `cabinetId`.
- Implements `create` (verifying patient and appointment exist under active cabinet before inserting).
- Implements `findAll` (returns all evolution notes for a patient).
- Implements `findOne` (returns details of a specific note).
- Implements `update` and `remove`.

#### [NEW] [evolutions.controller.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/evolutions/evolutions.controller.ts)
- Route handler mapped to `patients/:patientId/evolutions`.
- Protected by `JwtAuthGuard` and `RolesGuard`, decorated with `@Roles(Role.PRATICIEN)` to restrict access to practitioners only.
- Implements endpoints:
  - `POST /` - Create evolution note
  - `GET /` - List evolution notes for a patient
  - `GET /:id` - Get details of a note
  - `PATCH /:id` - Update a note
  - `DELETE /:id` - Delete a note

#### [NEW] [evolutions.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/evolutions/evolutions.module.ts)
- Declares the module structure, registering service, controller, and importing `PrismaModule`.

---

### Application Entry Modules

#### [MODIFY] [app.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/app.module.ts)
- Register `EvolutionsModule`.

---

## Verification Plan

### Automated Tests

- **Unit Tests**:
  - Create `apps/api/src/evolutions/evolutions.service.spec.ts` asserting:
    - Scoping by `cabinetId` in all queries.
    - Throwing `NotFoundException` if patient or appointment does not exist or belongs to another cabinet.
    - Validation limits on `painLevel`.
- **E2E Integration Tests**:
  - Create `apps/api/test/evolutions.e2e-spec.ts` testing:
    1. Practitioner creates a patient and appointment.
    2. Practitioner creates an evolution note (returns 201).
    3. Practitioner lists and retrieves the note details (returns 200).
    4. Secretary attempts to create an evolution note (returns 403 Forbidden).
    5. Secretary attempts to fetch patient evolution list or detail (returns 403 Forbidden).
    6. Practitioner updates the evolution note (returns 200).
    7. Practitioner deletes the note (returns 200).
  - Run tests:
    ```bash
    npx pnpm --filter @cabinet-kines/api test src/evolutions
    npx pnpm --filter @cabinet-kines/api test:e2e test/evolutions.e2e-spec.ts
    ```

### Manual Verification
- Test patient evolution endpoint routes using Postman or curl with practitioner and secretary tokens.
