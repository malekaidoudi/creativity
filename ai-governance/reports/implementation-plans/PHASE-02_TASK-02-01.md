# Implementation Plan - TASK-02-01: JWT Authentication Setup

## Goal Description
The objective of this task is to design and implement a secure, multi-tenant authentication system using JSON Web Tokens (JWT) and Passport.js for the CabinetKinés backend. This setup serves as the gatekeeper for patient and cabinet resources.

We will build the following core features:
1. **Password Hashing**: Securely process credentials using `bcryptjs`.
2. **Passport JWT Strategy**: Extract and validate access tokens from authorization headers.
3. **JWT Access & Refresh Token Flow**:
   - **Access Token**: Short-lived (15 minutes), passed in the JSON response payload.
   - **Refresh Token**: Long-lived (7 days), stored securely in an `HttpOnly`, `SameSite=Lax`, `Secure` cookie.
4. **Auth Guards**: Block access to protected cabinet assets for unauthenticated requests.
5. **Auth Endpoints**:
   - `POST /v1/auth/register`: Create a new Cabinet along with its owner Practitioner user in a database transaction.
   - `POST /v1/auth/login`: Authenticate users, issue access tokens, and store refresh tokens in cookies.
   - `POST /v1/auth/refresh`: Validate refresh cookies and issue fresh access tokens.
   - `POST /v1/auth/logout`: Expire and clear the refresh token cookie.
   - `GET /v1/auth/me`: Fetch profile data (excluding password hashes) of the authenticated user.
6. **Unified API Format**: Global NestJS interceptors and exception filters to format standard success/error responses according to the architecture schema.

---

## User Review Required

> [!IMPORTANT]
> **Refresh Token Cookie Storage**: The refresh token will be stored inside an `HttpOnly` cookie. This requires introducing the `cookie-parser` library in the NestJS application entry point (`main.ts`) to enable cookie parsing.

> [!WARNING]
> **Register Transaction Integrity**: The `POST /v1/auth/register` creates both a `Cabinet` and its initial admin `User` (Practitioner). If the user creation fails (e.g. duplicate email), the cabinet creation must roll back. This will be enforced using a Prisma database transaction (`$transaction`).

---

## Open Questions

> [!NOTE]
> **Q: Should registration return JWT tokens immediately, logging the user in?**
> *Recommendation*: Yes, after a successful registration, generating access and refresh tokens immediately provides a smoother user experience, avoiding a redundant redirection to the login screen.

---

## Proposed Changes

### Dependency Modifications

#### [MODIFY] [package.json](file:///Volumes/Data/Works/creatvité/apps/api/package.json)
- Add `cookie-parser` to `dependencies` to enable parsing of incoming refresh token cookies.
- Add `@types/cookie-parser` to `devDependencies` for TypeScript types.

---

### Core Security Middleware

#### [MODIFY] [main.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/main.ts)
- Register `cookie-parser` middleware: `app.use(cookieParser())`.

---

### Standard Response Logic

#### [NEW] [transform.interceptor.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/common/interceptors/transform.interceptor.ts)
- Implement a global `NestInterceptor` mapping successful return models to the standard format: `{ success: true, data }`.

#### [NEW] [http-exception.filter.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/common/filters/http-exception.filter.ts)
- Implement a global exception filter transforming thrown validation, auth, and database exceptions into the unified error format: `{ success: false, error: { code, message, details } }`.

---

### Auth DTOs

#### [NEW] [register.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/auth/dto/register.dto.ts)
- Fields: `cabinetName` (min length 2), `firstName` (min length 2), `lastName` (min length 2), `email` (valid email format), `password` (min length 8).
- Annotated with `class-validator` rules.

#### [NEW] [login.dto.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/auth/dto/login.dto.ts)
- Fields: `email` (valid email format), `password`.
- Annotated with `class-validator` rules.

---

### Jwt Strategy & Guards

#### [NEW] [jwt.strategy.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/auth/strategies/jwt.strategy.ts)
- Extends NestJS `PassportStrategy(Strategy)`.
- Configured to extract the JWT Bearer token from the `Authorization` header.
- Resolves user profiles against database records using `PrismaService`.

#### [NEW] [jwt-auth.guard.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/auth/guards/jwt-auth.guard.ts)
- Extends standard `AuthGuard('jwt')` to protect resource routes.

#### [NEW] [get-user.decorator.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/auth/decorators/get-user.decorator.ts)
- Custom param decorator to retrieve the authenticated `User` context from requests: `@GetUser() user: User`.

---

### Auth Module Implementation

#### [NEW] [auth.service.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/auth/auth.service.ts)
- `register()`: Hashes passwords with `bcryptjs`, runs a transaction creating the cabinet & user, and generates tokens.
- `login()`: Matches passwords using `bcryptjs.compare` and generates access and refresh tokens.
- `refresh()`: Verifies refresh token signatures and returns new access tokens.
- Helper methods to sign access tokens (15m) and refresh tokens (7d).

#### [NEW] [auth.controller.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/auth/auth.controller.ts)
- Exposes routes `/auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/me`.
- Sets cookies on response headers with appropriate parameters (`httpOnly: true`, `secure: true`, `sameSite: 'lax'`, `maxAge: 7 * 24 * 60 * 60 * 1000`).

#### [NEW] [auth.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/auth/auth.module.ts)
- Imports `PrismaModule`, `PassportModule`, and `JwtModule`.
- Registers controllers, services, and strategies.

#### [MODIFY] [app.module.ts](file:///Volumes/Data/Works/creatvité/apps/api/src/app.module.ts)
- Import `AuthModule` to load routes.

---

## Verification Plan

### Automated Tests
- **Unit Tests**:
  - Create `auth.service.spec.ts` mocking `PrismaService` database calls to check correct password hashing, validation logic, and token generation.
  - Create `auth.controller.spec.ts` testing registration/login payload processing.
- **E2E Integration Tests**:
  - Create `test/auth.e2e-spec.ts` validating full user flows:
    1. Register a new cabinet & user (`POST /auth/register`).
    2. Try logging in with invalid credentials (expects validation failure).
    3. Log in successfully (`POST /auth/login`), check response payload and verify `Set-Cookie` header.
    4. Access protected profile `/auth/me` (expects profile info).
    5. Refresh access token via `/auth/refresh` (expects new access token).
    6. Log out (`POST /auth/logout`), checking cookie clearing parameters.
  - Commands to run:
    ```bash
    npx pnpm --filter @cabinet-kines/api test
    npx pnpm --filter @cabinet-kines/api test:e2e
    ```

### Manual Verification
- Run the NestJS application locally (`pnpm --filter @cabinet-kines/api dev`).
- Test endpoints using curl or a Rest client (e.g. testing cookie persistence and authorization header validation).
