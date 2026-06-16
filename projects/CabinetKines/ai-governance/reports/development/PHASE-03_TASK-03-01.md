# DEVELOPMENT REPORT

TASK ID: TASK-03-01

PHASE: PHASE-03 (Patient Management)

AUTHOR: Developer AI

DATE: 2026-06-14

---

## Objective

The objective of this task was to implement the Patient Module backend service, validation structures, controller endpoints, and role-based medical security protections. This enables clinic staff to perform CRUD operations on patient records under strict multi-tenant isolation, with role-based restrictions stripping clinical data (`anamnesis` and `initialEvaluation`) from secretary users.

---

## Completed Work

We successfully built the following components, services, and validation schemas:
1. **Patient DTOs (`src/patients/dto/`)**:
   - **`CreatePatientDto`**: Asserts first/last name lengths (min 2), date strings (`birthDate`), valid emails, and positive CNAM ceiling numbers.
   - **`UpdatePatientDto`**: Defines optional parameters matching `CreatePatientDto` for partial updates.
   - **`QueryPatientDto`**: Handles offset pagination (`page`, `limit`), fuzzy searching (`search`), and boolean CNAM filter transformations (`isCnam` parsed via class-transformer).
2. **Patients Service (`src/patients/patients.service.ts`)**:
   - Scopes all queries, creates, updates, and deletes by the active tenant `cabinetId`.
   - Implements fuzzy searching using insensitive `contains` filters across names, phone numbers, and CNAM numbers.
   - Computes paginated listings with total counts and total pages metadata.
   - Implements `sanitizePatient` to strip clinical fields (`anamnesis`, `initialEvaluation`) for `SECRETAIRE` roles and maps Prisma `Decimal` types to javascript float numbers.
   - Safeguards write actions by throwing a `403 Forbidden` error if a secretary attempts to submit medical data.
3. **Patients Controller (`src/patients/patients.controller.ts`)**:
   - Maps endpoints `/v1/patients` protected by `JwtAuthGuard` and `RolesGuard`.
   - Restricts deletion (`DELETE /v1/patients/:id`) strictly to `PRATICIEN` accounts.
4. **App Module (`src/app.module.ts`)**:
   - Registered `PatientsModule` within the application imports.

---

## Repository Changes

Branches:
- `main`

Commits:
- None

Pull Requests:
- None

---

## Files Created

- `apps/api/src/patients/dto/create-patient.dto.ts`
- `apps/api/src/patients/dto/update-patient.dto.ts`
- `apps/api/src/patients/dto/query-patient.dto.ts`
- `apps/api/src/patients/patients.service.ts`
- `apps/api/src/patients/patients.controller.ts`
- `apps/api/src/patients/patients.module.ts`
- `apps/api/src/patients/patients.service.spec.ts`
- `apps/api/test/patients.e2e-spec.ts`

---

## Files Modified

- `apps/api/src/app.module.ts`
- `apps/api/test/users.e2e-spec.ts` (added unique email suffix and UUID check safety filters)

---

## Tests Executed

Automated validation checks:
- **Unit Tests**: Ran `npx pnpm --filter @cabinet-kines/api test src/patients` resulting in 14 passing specs (100% success rate).
- **Full Unit Tests**: Ran `npx pnpm --filter @cabinet-kines/api test` resulting in 40 passing specs (100% success rate).
- **E2E Integration Tests**: Ran `npx pnpm --filter @cabinet-kines/api test:e2e` resulting in 37 passing specs (100% success rate) verifying all CRUD authorization and sanitisation pathways.
- **Monorepo Linting**: Ran `npx pnpm lint` which compiles cleanly with 0 errors and warnings.
- **Monorepo Build**: Ran `npx pnpm build` which compiles cleanly with 0 errors and warnings.

---

## Code Quality Self-Review

Architecture respected:
- YES (Standard NestJS controller-service encapsulation; multi-tenant isolation scoped on every prisma query; explicit request/response sanitisation).

Code duplication:
- NONE

Performance concerns:
- NONE (Indexed database queries for `cabinetId`, `lastName`, and `firstName`).

Security concerns:
- NONE (Comprehensive test suite covering role-based restrictions, write protection, and tenant boundary verification).

---

## Problems Encountered

- **Prettier Lint Formatting**: Initial file creations failed ESLint rules checks due to space indentations and string quote rules.
  *Resolution*: Ran `npx pnpm --filter @cabinet-kines/api run format` formatting all codebases to resolve rules conflicts.
- **E2E Parallel Run Email conflicts**: Jest runs specs concurrently leading to race conditions if two tests use identical registration emails.
  *Resolution*: Appended a random base-36 string suffix to emails generated inside E2E tests, ensuring isolation.
- **UUID Empty String Deletion crash**: Test failures left `cabinetId` empty, crashing `afterAll()` cleanups due to Prisma expecting valid UUID lengths.
  *Resolution*: Implemented `if (cabinetId)` check safety wrappers before cleaning records.
