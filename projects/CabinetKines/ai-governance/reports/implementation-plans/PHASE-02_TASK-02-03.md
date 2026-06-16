# Implementation Plan - TASK-02-03: Cabinet Management Backend

## Goal Description
The objective of this task is to implement the Cabinet settings module for the CabinetKinés backend. This module enables practitioners to customize practice information (such as clinic names, emails, phones, opening hours, and session types/pricing rules) under multi-tenant constraints.

We will build the following:
1. **Cabinet DTOs**:
   - `SessionTypeDto`: Validates individual session names, durations (minutes), and prices (Dinars Tunisiens).
   - `UpdateCabinetDto`: Validates practice parameters (name, address, email, phone, logo) and maps structural object keys (such as `openingHours` and `sessionTypes`) with nested validator logic.
2. **Tenant-Scoped Cabinets Service**:
   - `findOne(cabinetId)`: Fetches cabinet configurations matching the active tenant. Throws `NotFoundException` if no match occurs.
   - `update(cabinetId, dto)`: Updates cabinet properties in the database under tenant scoping.
3. **Cabinets Controller (`/cabinet`)**:
   - Exposed routes:
     - `GET /cabinet`: Returns active practice settings. Open to all authenticated cabinet employees (`PRATICIEN` and `SECRETAIRE`).
     - `PATCH /cabinet`: Updates active practice settings. Restricted to `PRATICIEN` roles.
   - Binds `JwtAuthGuard` and `RolesGuard`.

---

## User Review Required

> [!IMPORTANT]
> **Weekly Schedule and Session Type JSON Layouts**: `openingHours` and `sessionTypes` are stored as JSON structures inside PostgreSQL. `UpdateCabinetDto` enforces schema checks on updates to prevent malformed properties from entering client layouts.

---

## Open Questions

> [!NOTE]
> **Q: Should the secretary be allowed to read cabinet details?**
> *Recommendation*: Yes. The authorization matrix specifies that `Cabinet settings` is `Read-only` for secretaries. They need this data to print headers on invoices/receipts or configure calendar grids, but they must be blocked from modifying details.

---

## Proposed Changes

### Cabinets DTOs

#### [NEW] [update-cabinet.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/cabinets/dto/update-cabinet.dto.ts)
- Defines validator rules for `UpdateCabinetDto` and `SessionTypeDto`. Binds nested `class-transformer` properties.

---

### Cabinets Module Files

#### [NEW] [cabinets.service.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/cabinets/cabinets.service.ts)
- `findOne(cabinetId)`: Queries `prisma.cabinet.findUnique()` with the context tenant ID.
- `update(cabinetId, dto)`: Calls `prisma.cabinet.update()` scoped to the active tenant.

#### [NEW] [cabinets.controller.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/cabinets/cabinets.controller.ts)
- Binds controller routes to `@Controller('cabinet')`.
- Integrates `JwtAuthGuard` and `RolesGuard`.
- Decorates `PATCH /` handler with `@Roles(Role.PRATICIEN)` to enforce updates validation checks.

#### [NEW] [cabinets.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/cabinets/cabinets.module.ts)
- Wires up cabinets service and controller, importing `PrismaModule`.

---

### Application Core Module

#### [MODIFY] [app.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/app.module.ts)
- Import `CabinetsModule`.

---

## Verification Plan

### Automated Tests
- **Unit Tests**:
  - Add `cabinets.service.spec.ts` mocking `PrismaService` to check standard queries, updates mapping, and database exception throws.
- **E2E Integration Tests**:
  - Create `test/cabinets.e2e-spec.ts` testing:
    1. Practitioner logs in, queries `GET /v1/cabinet` (expects 200).
    2. Secretary logs in, queries `GET /v1/cabinet` (expects 200).
    3. Secretary attempts to edit cabinet settings `PATCH /v1/cabinet` (expects `403 Forbidden`).
    4. Practitioner edits settings successfully: changes clinic phone and customizes session types (expects 200).
    5. Practitioner attempts to pass invalid types like negative session duration/price (expects `400 Bad Request`).
  - Run:
    ```bash
    npx pnpm --filter @cabinet-kines/api test
    npx pnpm --filter @cabinet-kines/api test:e2e
    ```

### Manual Verification
- Test GET/PATCH endpoints from a local NestJS server mapping outputs against the Postgres DB instance.
