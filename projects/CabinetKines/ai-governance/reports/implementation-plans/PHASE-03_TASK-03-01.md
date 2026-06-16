# Implementation Plan - TASK-03-01: Patient Module Backend

## Goal Description
The objective of this task is to implement the Patient Module backend services, validation DTOs, controller endpoints, and role-based access restrictions for the digital patient record system in CabinetKinés.

This module will support:
1. **Multi-tenant Isolation**: All queries, creations, updates, and deletions will be strictly scoped by the active tenant `cabinetId` from JWT payloads.
2. **Patient CRUD Endpoints**: Under the `/patients` route (with global prefix `v1`).
3. **Tunisian CNAM Insurance Support**: Integrates patient parameters for CNAM number, healthcare filiere, and annual ceiling.
4. **Searching and Filtering**: Query patients by matching first name, last name, phone, or CNAM number, with options to filter by active CNAM coverage.
5. **Pagination**: Return paginated results including pagination metadata (`total`, `page`, `limit`, `totalPages`).
6. **Role-Based Medical Data Protection**: Secretary (`SECRETAIRE`) users will be restricted from reading medical data (`anamnesis`, `initialEvaluation`) in query results. They will also be barred from submitting updates to these clinical parameters (throwing a `403 Forbidden` exception).

---

## User Review Required

> [!IMPORTANT]
> **Secretary Access Control**: Secretaries (`SECRETAIRE`) need to access general patient information for scheduling and billing purposes. However, they must be strictly barred from seeing or modifying clinical medical data (`anamnesis` and `initialEvaluation`). 
> - If a secretary fetches patients, these fields will be stripped.
> - If a secretary attempts to submit a payload containing `anamnesis` or `initialEvaluation` modifications, the API will reject the request with a `403 Forbidden` exception.

> [!WARNING]
> **Delete Restrict**: Patient record deletion (`DELETE /v1/patients/:id`) will be restricted strictly to `PRATICIEN` accounts because deleting patient history is a highly critical administrative action.

---

## Open Questions

> [!NOTE]
> **Q: Should the CNAM ceiling validation assert a maximum value?**
> *Recommendation*: We will validate that the ceiling is a positive decimal number (`@Min(0)`). We will not enforce an upper bound in the backend, allowing flexibility for future policy adjustments.

---

## Proposed Changes

### Patients DTOs

#### [NEW] [create-patient.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/patients/dto/create-patient.dto.ts)
- Fields:
  - `firstName` (string, min 2 chars)
  - `lastName` (string, min 2 chars)
  - `birthDate` (optional date string)
  - `phone` (optional string)
  - `email` (optional valid email format)
  - `address` (optional string)
  - `profession` (optional string)
  - `cnamNumber` (optional string)
  - `cnamFiliere` (optional string)
  - `cnamCeiling` (optional positive number)
  - `anamnesis` (optional string)
  - `initialEvaluation` (optional object)

#### [NEW] [update-patient.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/patients/dto/update-patient.dto.ts)
- Optional fields matching `CreatePatientDto`.

#### [NEW] [query-patient.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/patients/dto/query-patient.dto.ts)
- Search and query parameters:
  - `search` (optional string)
  - `isCnam` (optional boolean, parsed via `class-transformer` transform)
  - `page` (optional integer, min 1, default 1)
  - `limit` (optional integer, min 1, max 100, default 10)

---

### Patients Module

#### [NEW] [patients.service.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/patients/patients.service.ts)
- Scopes queries by `cabinetId`.
- Implements `findAll` with OR filtering for name/phone/CNAM search, `isCnam` filter predicates, and offset pagination.
- Implements `findOne`, `create`, `update`, and `remove`.
- Implements `sanitizePatient` method to strip `anamnesis` and `initialEvaluation` from payloads for `SECRETAIRE` roles, and maps Prisma `Decimal` to float.

#### [NEW] [patients.controller.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/patients/patients.controller.ts)
- Route handler mapped to `patients` under global `v1` prefix.
- Configures `JwtAuthGuard` and `RolesGuard`.
- Implements endpoints:
  - `GET /patients` - Query list (both roles)
  - `GET /patients/:id` - Single retrieval (both roles)
  - `POST /patients` - Create patient (both roles, throws 403 for secretaries submitting medical fields)
  - `PATCH /patients/:id` - Update patient (both roles, throws 403 for secretaries submitting medical fields)
  - `DELETE /patients/:id` - Remove patient (Restricted to `PRATICIEN` role)

#### [NEW] [patients.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/patients/patients.module.ts)
- Declares the module structure, registering controller and service.

---

### Application Entry Modules

#### [MODIFY] [app.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/app.module.ts)
- Imports `PatientsModule`.

---

## Verification Plan

### Automated Tests

- **Unit Tests**:
  - Create `apps/api/src/patients/patients.service.spec.ts` asserting:
    - Queries returned are filtered by user's `cabinetId`.
    - Medical data (`anamnesis`, `initialEvaluation`) is missing in result objects if requester has `SECRETAIRE` role.
    - Throwing error if `SECRETAIRE` tries to write medical data.
    - CNAM filters correctly matching/excluding non-null CNAM numbers.
- **E2E Integration Tests**:
  - Create `apps/api/test/patients.e2e-spec.ts` testing:
    1. Practitioner creates a patient with medical data (returns 201).
    2. Secretary fetches the patient list and detail (returned fields exclude `anamnesis`/`initialEvaluation`).
    3. Secretary attempts to create a patient with `anamnesis` (returns 403 Forbidden).
    4. Secretary attempts to update a patient with `initialEvaluation` (returns 403 Forbidden).
    5. Secretary updates a patient's personal details like `phone` successfully (returns 200).
    6. Secretary attempts to delete a patient (returns 403 Forbidden).
    7. Practitioner deletes the patient successfully (returns 200).
  - Run the test suite:
    ```bash
    npx pnpm --filter @cabinet-kines/api test
    npx pnpm --filter @cabinet-kines/api test:e2e
    ```

### Manual Verification
- Seed the database with default users and test endpoints using REST clients with practitioner and secretary bearer tokens.
