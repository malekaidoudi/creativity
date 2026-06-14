# DEVELOPMENT REPORT

TASK ID: TASK-02-01

PHASE: PHASE-02 (Authentication & User Management)

AUTHOR: Developer AI

DATE: 2026-06-14

---

## Objective

The objective of this task was to implement a secure, multi-tenant authentication system using JSON Web Tokens (JWT) and Passport.js for the CabinetKinés backend. This setup controls access to cabinet settings, patients, sessions, and documents.

---

## Completed Work

We successfully completed the following features and integrations:
1. **Cookie Parsing & Middleware Registration**:
   - Installed `cookie-parser` and `@types/cookie-parser` in `apps/api`.
   - Registered `cookie-parser` in `main.ts` to support reading and clearing refresh tokens via HttpOnly cookies.
2. **Passport JWT Strategy & Custom Decorators**:
   - Implemented `JwtStrategy` extracting Bearer tokens from request authorization headers and loading/validating active user contexts.
   - Built `JwtAuthGuard` extending NestJS standard guards to protect resource routes.
   - Created a custom param decorator `@GetUser()` to easily extract user details from execution context.
3. **Multi-Tenant Registration & Hashing**:
   - Implemented password hashing using `bcryptjs` (salt rounds: 10).
   - Designed transactional registration logic: `POST /v1/auth/register` creates a `Cabinet` and its initial admin `User` (Practitioner) atomically within a Prisma `$transaction` block, rolling back if email conflicts arise.
   - Set up registration to immediately return JWT tokens on success, optimizing the sign-up onboarding flow.
4. **Login, Refresh, & Session Lifecycles**:
   - `POST /v1/auth/login`: Verifies user active status, checks hashed password, and logs users in. Sets long-lived refresh tokens in cookies.
   - `POST /v1/auth/refresh`: Verifies the cookie refresh token signature and issues a fresh access token (valid for 15 minutes).
   - `POST /v1/auth/logout`: Clears the client's refresh token cookie.
   - `GET /v1/auth/me`: Serves sanitized user records to authenticated clients.
5. **Unified Success & Exception Formats**:
   - Implemented `TransformInterceptor` wrapping successful endpoints data in `{ success: true, data }` structures.
   - Implemented `HttpExceptionFilter` converting validation, authorization, and database exceptions into standardised error layouts: `{ success: false, error: { code, message, details } }`.
6. **Robust Testing Validation**:
   - Wrote comprehensive mock unit tests checking hashing, verification logic, and credentials matching.
   - Wrote E2E integration tests against the live dockerized PostgreSQL instance testing registration, login, guard validation, cookie lifecycles, and logout.
   - All tests, builds, and ESLint checks run successfully with zero errors.

---

## Repository Changes

Branches:
- `main`

Commits:
- `c8690cc54176cf36ec17d6537dbcdb65b1695574` ("feat(api): implement JWT authentication setup with access & refresh token cookie flow")

Pull Requests:
- None

---

## Files Created

- `apps/api/src/auth/dto/register.dto.ts`
- `apps/api/src/auth/dto/login.dto.ts`
- `apps/api/src/auth/strategies/jwt.strategy.ts`
- `apps/api/src/auth/guards/jwt-auth.guard.ts`
- `apps/api/src/auth/decorators/get-user.decorator.ts`
- `apps/api/src/auth/auth.service.ts`
- `apps/api/src/auth/auth.service.spec.ts`
- `apps/api/src/auth/auth.controller.ts`
- `apps/api/src/auth/auth.module.ts`
- `apps/api/src/common/interceptors/transform.interceptor.ts`
- `apps/api/src/common/filters/http-exception.filter.ts`
- `apps/api/test/auth.e2e-spec.ts`

---

## Files Modified

- `apps/api/package.json`
- `apps/api/src/app.module.ts`
- `apps/api/src/main.ts`
- `pnpm-lock.yaml`

---

## Tests Executed

Unit tests:
- Jest unit tests on `src/auth/auth.service.spec.ts` and `src/app.controller.spec.ts` (10 passed, 100% success rate).

Integration tests:
- Jest E2E tests on `test/auth.e2e-spec.ts` and `test/app.e2e-spec.ts` (10 passed, 100% success rate).

Manual tests:
- **Build Checks**: Ran `pnpm build` across all workspaces; compiled cleanly.
- **Lint Checks**: Ran `pnpm lint` across all workspaces; completed with 0 errors.

---

## Code Quality Self-Review

Architecture respected:
YES

Code duplication:
NONE

Performance concerns:
NONE

Security concerns:
NONE (All critical credentials are hashed, cookies are configured with HttpOnly, secure, and lax parameters, and validation guards protect all routes).

UI/UX consistency:
VALIDATED (Not applicable).

---

## Problems Encountered

- **Strict isolatedModules Decorated Types**: TypeScript with `isolatedModules: true` forbids importing classes/types used in decorators without namespace qualifiers.
  *Resolution*: Imported Express namespaces `* as express` and explicitly typed method request/responses as `express.Request` and `express.Response` inside the controller.
- **TS4053 SanitizedUser Type Exposure**: Unexported service interfaces used inside public controller methods throw declaration naming compile errors.
  *Resolution*: Exported the `SanitizedUser` interface from `auth.service.ts` and explicitly declared method return types.
- **Express clearCookie Format**: Express clearCookie outputs `Expires=1970` headers instead of `Max-Age=0` in some configurations, breaking simple E2E string assertions.
  *Resolution*: Updated test regex assertions to expect either `Max-Age=0` or `Expires=Thu, 01 Jan 1970`.

---

## Decisions Requested From CTO

- None.

---

## Recommendations

- Utilize the `@GetUser()` decorator across all future resource modules (e.g. Patients, Appointments) to fetch validated practitioner profile data securely.
