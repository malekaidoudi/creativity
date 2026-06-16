# IMPLEMENTATION PLAN

TASK ID: TASK-01-03

PHASE: PHASE-01 (Foundation & Infrastructure)

CREATED BY:
Developer AI

DATE: 2026-06-14

---

## Task Understanding

The objective of this task is to initialize, configure, and secure the Backend application using the NestJS framework inside the `apps/api/` directory. This project will serve as the REST API server for CabinetKinés, built with TypeScript, Prisma ORM, Jest testing, and security middlewares.

Specifically, we will:
1. Initialize the NestJS boilerplate configurations inside `apps/api/`.
2. Configure core dependencies, scripts, and runtime parameters.
3. Configure TypeScript with strict compile parameters.
4. Initialize the Prisma ORM configuration (client generator and datasource provider mapping, without writing entity schemas yet).
5. Configure ESLint and Prettier for the backend styling standards.
6. Configure environment variables validation using `@nestjs/config` and `class-validator`.
7. Configure security middleware safeguards including CORS policies and Helmet security headers.
8. Scaffold the modular directory structure containers for subsequent feature development.
9. Implement a `/v1/health` status check endpoint.

We must strictly create structural configurations and scaffolds, without writing business logic modules or schema tables yet.

---

## Affected Components

Frontend:
- None.

Backend:
- The entire backend server framework configuration, bootstrap pipeline, and scaffold structure under `apps/api/` will be initialized.

Database:
- Prisma CLI will be initialized and a template `schema.prisma` will be created. No database tables will be written in this task.

Infrastructure:
- Port configurations and CORS integrations will be linked to support client origins.

---

## Files To Create

- `apps/api/nest-cli.json` - NestJS CLI configuration.
- `apps/api/tsconfig.json` - Backend compiler configuration.
- `apps/api/tsconfig.build.json` - Production build compiler options.
- `apps/api/.eslintrc.js` - ESLint configuration.
- `apps/api/.prettierrc` - Prettier code formatting config.
- `apps/api/src/main.ts` - Bootstrapper file setting up Helmet, CORS, Global API Prefix (`/v1`), and Global Validation Pipes.
- `apps/api/src/app.module.ts` - Main root module loading configuration modules and initial controller/service.
- `apps/api/src/app.controller.ts` - Basic controller mapping the `/health` check.
- `apps/api/src/app.service.ts` - Basic service providing server status details.
- `apps/api/src/app.controller.spec.ts` - App module unit tests.
- `apps/api/src/config/configuration.ts` - Environment variables configuration mapping object.
- `apps/api/src/config/validation.ts` - Environment variables schema validator script.
- `apps/api/src/prisma/prisma.service.ts` - NestJS service wrapper for Prisma Client.
- `apps/api/src/prisma/prisma.module.ts` - Globally exported Prisma client module wrapper.
- `apps/api/prisma/schema.prisma` - Base Prisma datasource and client schema definition.
- `apps/api/test/app.e2e-spec.ts` - E2E endpoint integrations tests.
- `apps/api/test/jest-e2e.json` - Jest configurations for E2E testing.
- Scaffold folder layout (creating directory containers + `.gitkeep` files):
  - `apps/api/src/auth/dto/`, `apps/api/src/auth/guards/`, `apps/api/src/auth/strategies/`, `apps/api/src/auth/decorators/`
  - `apps/api/src/users/dto/`
  - `apps/api/src/cabinets/dto/`
  - `apps/api/src/patients/dto/`
  - `apps/api/src/appointments/dto/`
  - `apps/api/src/evolutions/dto/`
  - `apps/api/src/payments/dto/`
  - `apps/api/src/common/decorators/`, `apps/api/src/common/filters/`, `apps/api/src/common/interceptors/`, `apps/api/src/common/pipes/`, `apps/api/src/common/dto/`

---

## Files To Modify

- `apps/api/package.json` - Populate with appropriate scripts, dependencies, and devDependencies.

---

## Technical Approach

1. **Boilerplate Scaffolding**:
   - Initialize a temporary NestJS workspace using the CLI in a non-interactive runner command:
     ```bash
     npx @nestjs/cli new apps/api_temp --package-manager pnpm --skip-git --skip-install
     ```
   - Copy configuration parameters, CLI config maps, and base `src/` modules over to `apps/api/`, then delete `apps/api_temp`.

2. **Dependencies Setup**:
   - **Dependencies**: `@nestjs/core`, `@nestjs/common`, `@nestjs/platform-express`, `@nestjs/config`, `@nestjs/passport`, `@nestjs/jwt`, `passport`, `passport-jwt`, `bcrypt`, `class-validator`, `class-transformer`, `@prisma/client`, `helmet`.
   - **DevDependencies**: `@nestjs/cli`, `@nestjs/schematics`, `@nestjs/testing`, `typescript`, `@types/node`, `@types/express`, `@types/passport-jwt`, `@types/bcrypt`, `prisma`, `ts-node`, `ts-loader`, `tsconfig-paths`, `jest`, `@types/jest`, `ts-jest`, `supertest`, `@types/supertest`, `eslint`, `@typescript-eslint/parser`, `@typescript-eslint/eslint-plugin`, `prettier`, `eslint-config-prettier`, `eslint-plugin-prettier`.

3. **Compiler Tuning**:
   - Set up NestJS compilation rules inside `tsconfig.json` and `tsconfig.build.json`.
   - Enable strict checks inside compiler options (`strict: true, noImplicitAny: true, strictNullChecks: true, noUnusedLocals: true, noUnusedParameters: true`).

4. **Prisma Initialization**:
   - Run `npx prisma init --datasource-provider postgresql` to scaffold the `prisma/` folder structure.
   - Wrote base `prisma/schema.prisma` mapping postgresql provider and generating client files:
     ```prisma
     datasource db {
       provider = "postgresql"
       url      = env("DATABASE_URL")
     }

     generator client {
       provider = "prisma-client-js"
     }
     ```
   - Set up `DATABASE_URL` inside `.env.example`.

5. **Configuration Management**:
   - Create `src/config/configuration.ts` mapping port, node env, database URL, and JWT settings.
   - Create environment validation rules using `class-validator` inside `src/config/validation.ts` to assert that core variables (like JWT secrets and DB URLs) are set correctly on server startup.
   - Register the `ConfigModule` inside `AppModule`.

6. **Middlewares and Security**:
   - Configure Helmet inside `src/main.ts` to enforce secure headers.
   - Set up CORS origins checking whitelist matches against configuration values.
   - Add a global endpoint prefix `/v1`.
   - Register global validation pipes (`ValidationPipe`) with `transform: true` enabled.

7. **Core Module Scaffolding**:
   - Create directories and insert `.gitkeep` placeholder files matching the package model list.

8. **Health Check Endpoint**:
   - Create `src/app.controller.ts` with a `GET /health` handler (mapped under `/v1/health` globally) returning the status, API version, and a datetime timestamp.

---

## Data Model Changes

- None in this task (schema tables will be mapped in TASK-01-04).

---

## API Changes

### GET /v1/health
Returns:
```json
{
  "status": "ok",
  "timestamp": "2026-06-14T01:53:53Z",
  "version": "0.1.0-alpha"
}
```

---

## UI/UX Changes

- None.

---

## Security Considerations

Authentication.
- None in this task (scaffold folders only).

Authorization.
- None.

Input validation.
- Registered global validation pipes (`ValidationPipe`) to validate DTO request bodies against `class-validator` decorator parameters.

Data protection.
- Registered Helmet to add headers preventing clickjacking, XSS, and MIME-sniffing.
- CORS policy restricts backend interactions to whitelisted hostnames only.

---

## Testing Strategy

Unit tests:
- Execute `npx pnpm --filter @cabinet-kines/api run test` to verify `AppController` logic.

Integration tests:
- Execute `npx pnpm --filter @cabinet-kines/api run test:e2e` to verify E2E integration on `/v1/health`.

Manual tests:
- Build package: `npx pnpm --filter @cabinet-kines/api run build`.
- Execute linter: `npx pnpm --filter @cabinet-kines/api run lint`.
- Start dev server: `npx pnpm --filter @cabinet-kines/api run start:dev` and call `http://localhost:3000/v1/health`.

---

## Risks

- **NestJS CLI folder conflicts**: CLI fails when folders are not empty.
  *Mitigation*: Initialize in a temp subdirectory and merge/copy files into the workspace structure.
- **Prisma Client Generation errors**: Prisma client can fail during clean monorepo builds.
  *Mitigation*: Run `prisma generate` post-install or during the build phase.

---

## Questions For CTO

- Do you agree with wrapping Prisma Client inside a globally exported module wrapper (`PrismaModule`), which exposes `PrismaService` throughout the backend app?
  *(Recommendation: Yes, this ensures that database connection context is managed as a singleton lifecycle instance across NestJS modules).*

---

STATUS:
WAITING_FOR_CTO_APPROVAL
