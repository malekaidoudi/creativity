# Implementation Plan - TASK-02-02: User Management Backend

## Goal Description
The objective of this task is to implement the User Management backend services and endpoints for CabinetKinés. This module enables practitioners to perform tenant-scoped CRUD operations on cabinet staff (such as registering additional practitioners or secretaries).

We will implement:
1. **Roles Guard**: A custom NestJS guard (`RolesGuard`) and decorator (`@Roles()`) to restrict actions based on user roles. According to the authorization matrix, only `PRATICIEN` accounts can list, create, update, or deactivate users.
2. **DTOs with Validations**:
   - `CreateUserDto`: Asserts unique emails, password length (min 8), names, and roles (`PRATICIEN`, `SECRETAIRE`).
   - `UpdateUserDto`: Validation for optional name updates, email updates, role updates, and active status.
3. **Tenant-Scoped Users Service**:
   - `findAll(cabinetId)`: Fetches users belonging to the active cabinet.
   - `create(cabinetId, dto)`: Hashes passwords with `bcryptjs` and creates users in the database under the active cabinet context.
   - `update(cabinetId, userId, dto)`: Modifies user profiles (hashing passwords if updated).
   - `deactivate(cabinetId, userId)`: Sets `isActive = false` to soft-delete/deactivate accounts.
4. **Users Controller (`/cabinet/users`)**:
   - Exposed routes:
     - `GET /cabinet/users` - List cabinet users.
     - `POST /cabinet/users` - Create user.
     - `PATCH /cabinet/users/:id` - Update user.
     - `DELETE /cabinet/users/:id` - Deactivate/Disable user account.
   - Protected by `JwtAuthGuard` and `RolesGuard(Role.PRATICIEN)`.

---

## User Review Required

> [!IMPORTANT]
> **Soft Delete / Deactivation**: Deactivating a user will set the `isActive` flag to `false` in the database, preventing login. The user record is not physically deleted to preserve history of appointments, payments, and evolutions.

---

## Open Questions

> [!NOTE]
> **Q: Should a practitioner be allowed to deactivate their own account via the DELETE endpoint?**
> *Recommendation*: No. A safeguard should be added in the controller/service layer preventing practitioners from deactivating themselves to ensure the cabinet always retains at least one active practitioner.

---

## Proposed Changes

### Authorization Components

#### [NEW] [roles.decorator.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/auth/decorators/roles.decorator.ts)
- Custom decorator `@Roles(...roles: Role[])` to register metadata on endpoints.

#### [NEW] [roles.guard.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/auth/guards/roles.guard.ts)
- Enforces role verification by comparing token payload roles against the handler's `@Roles` metadata.

---

### Users DTOs

#### [NEW] [create-user.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/users/dto/create-user.dto.ts)
- Fields: `email` (valid format), `password` (min 8), `firstName` (min 2), `lastName` (min 2), `role` (enum check).

#### [NEW] [update-user.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/users/dto/update-user.dto.ts)
- Optional fields: `email`, `password`, `firstName`, `lastName`, `role`, `isActive`.

---

### Users Module

#### [NEW] [users.service.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/users/users.service.ts)
- CRUD operations wrapping database queries using `PrismaService`.
- Scopes all queries using `cabinetId` derived from request payloads.
- Uses `bcryptjs` to hash password updates.

#### [NEW] [users.controller.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/users/users.controller.ts)
- Controller mapping routes under `@Controller('cabinet/users')`.
- Binds global `JwtAuthGuard` and `RolesGuard`.
- Decorates endpoints with `@Roles(Role.PRATICIEN)` to enforce authorization.

#### [NEW] [users.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/users/users.module.ts)
- Declares service, controller, and exports `UsersService`.

---

### Application Entry Modules

#### [MODIFY] [app.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/app.module.ts)
- Import `UsersModule`.

---

## Verification Plan

### Automated Tests
- **Unit Tests**:
  - Mock `PrismaService` inside `users.service.spec.ts` to assert tenant query scopes, user creations, password hash triggers, and deactivation safeguards.
  - Create controller specs verifying that route parameters map to service arguments.
- **E2E Integration Tests**:
  - Add `test/users.e2e-spec.ts` testing CRUD endpoint operations:
    1. Practitioner logs in, calls `GET /v1/cabinet/users`, retrieves staff.
    2. Practitioner creates a new secretary account `POST /v1/cabinet/users`.
    3. New secretary logs in successfully.
    4. Secretary tries to query `GET /v1/cabinet/users` (expects `403 Forbidden`).
    5. Practitioner updates secretary name `PATCH /v1/cabinet/users/:id`.
    6. Practitioner deactivates secretary `DELETE /v1/cabinet/users/:id`.
    7. Disabled secretary tries logging in (expects `401 Unauthorized`).
    8. Practitioner tries to self-deactivate (expects `400 Bad Request`).
  - Run:
    ```bash
    npx pnpm --filter @cabinet-kines/api test
    npx pnpm --filter @cabinet-kines/api test:e2e
    ```

### Manual Verification
- Launch NestJS API locally and test listing/creation access privileges from Postman/curl.
