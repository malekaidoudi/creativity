# Implementation Plan - TASK-05-01: Payment Module Backend

This document outlines the architecture, data models, validation rules, and API specifications for implementing the Payment Module Backend (TASK-05-01).

## Goal Description

The objective of this task is to implement the Payment Module Backend for the CabinetKinés application. This module provides complete CRUD operations for recording patient payments, mapping payments to specific appointments, filtering and querying receipts by patient/date/payment method, and ensuring strict multi-tenant isolation. Both practitioners (`PRATICIEN`) and receptionists (`SECRETAIRE`) will have authorization to perform CRUD operations on payments.

---

## User Review Required

> [!IMPORTANT]
> **Strict Patient-Appointment Coherence Verification**
> When creating or updating a payment mapped to a specific `appointmentId`, the backend will validate that:
> 1. The appointment exists and belongs to the user's active cabinet.
> 2. The appointment's `patientId` matches the payment's `patientId`.
> If these conditions are not met, the request will fail with a `400 Bad Request` or `404 Not Found` error. This guarantees database consistency and clinical payment mapping accuracy.

> [!NOTE]
> **Payment Methods & Tunisian Context**
> The backend supports three specific payment methods defined in `schema.prisma`:
> - `ESPECES` (Cash)
> - `CHEQUE` (Cheque)
> - `CNAM` (Tunisian Health Insurance coverage)
> If the payment method is `CNAM`, additional properties (`isCnam: true` and an optional `cnamReference` string) are stored to track insurance details.

---

## Open Questions

* No open questions at this time.

---

## Proposed Changes

### Payments DTOs

#### [NEW] [create-payment.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/payments/dto/create-payment.dto.ts)
- Inputs:
  - `patientId`: UUID (required).
  - `appointmentId`: UUID (optional).
  - `amount`: Number (required, min 0, validated with `@Type(() => Number)` and `@Min(0)`).
  - `paymentMethod`: Enum `PaymentMethod` (required, mapping to `ESPECES` | `CHEQUE` | `CNAM`).
  - `isCnam`: Boolean (optional, default `false`).
  - `cnamReference`: String (optional).
  - `notes`: String (optional).
  - `paymentDate`: ISO DateString (optional, defaults to current time).

#### [NEW] [update-payment.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/payments/dto/update-payment.dto.ts)
- Allows editing all parameters. All fields are marked `@IsOptional()`.

#### [NEW] [query-payment.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/payments/dto/query-payment.dto.ts)
- Query filters:
  - `patientId`: UUID (optional).
  - `startDate`: ISO DateString (optional).
  - `endDate`: ISO DateString (optional).
  - `paymentMethod`: Enum `PaymentMethod` (optional).

---

### Payments Core Module

#### [NEW] [payments.service.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/payments/payments.service.ts)
- Implements operations scoped to the active user's `cabinetId` tenant:
  - `create`:
    - Verifies patient exists in the active cabinet (404 if not).
    - If `appointmentId` is provided, verifies that the appointment exists and belongs to the same patient (400/404 if mismatch).
    - Creates a new `Payment` entry.
  - `findAll`:
    - Queries payments filtered by optional query fields (`patientId`, `startDate`, `endDate`, `paymentMethod`).
    - Includes `patient` (id, firstName, lastName) and `appointment` details.
  - `findOne`:
    - Retrieves a single payment by ID, enforcing active `cabinetId` boundary.
  - `update`:
    - Loads the existing payment.
    - Validates changes to `patientId` or `appointmentId` rules.
    - Performs update and returns the refreshed payment record.
  - `remove`:
    - Deletes the payment record.

#### [NEW] [payments.controller.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/payments/payments.controller.ts)
- Exposes routes under `/payments` prefix.
- Protected by `JwtAuthGuard` and `RolesGuard`. Accessible by both `PRATICIEN` and `SECRETAIRE` roles.
- Binds standard parameter decorators: `@GetUser('cabinetId')`, `@Body()`, `@Query()`, `@Param('id')`.

#### [NEW] [payments.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/payments/payments.module.ts)
- Declares `PaymentsController`, `PaymentsService`, imports `PrismaModule`, and exports `PaymentsService`.

---

### Application Configuration

#### [MODIFY] [app.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/app.module.ts)
- Import and register `PaymentsModule` in imports array.

---

## Verification Plan

### Automated Tests
- **Unit Tests (`src/payments/payments.service.spec.ts`)**:
  - Assert core operations work as expected.
  - Test patient-cabinet validation rules.
  - Test patient-appointment mismatch assertions.
  - Verify query filters operate correctly.
- **E2E Integration Tests (`test/payments.e2e-spec.ts`)**:
  - Verify endpoint security validations (JWT and roles).
  - Assert request validation schemas.
  - Verify complete lifecycle (create, query, retrieve, edit, remove) with multi-tenant cabinet separations.

```bash
# Execute payment test suites
npx pnpm --filter @cabinet-kines/api test src/payments
npx pnpm --filter @cabinet-kines/api test:e2e test/payments.e2e-spec.ts
```

### Manual Verification
- Populate the database with test patients and appointments.
- Submit raw HTTP requests verifying that validation rejects mismatching patients, negative values, or incorrect payment enums, and returns exact decimal totals.
