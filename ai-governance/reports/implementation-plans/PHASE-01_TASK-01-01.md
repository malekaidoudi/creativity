# IMPLEMENTATION PLAN

TASK ID: TASK-01-01

PHASE: PHASE-01 (Foundation & Infrastructure)

CREATED BY:
Developer AI

DATE: 2026-06-14

---

## Task Understanding

The objective of this task is to initialize the multi-tenant SaaS application monorepo structure using `pnpm` workspaces as specified in the repository layout. We will set up the workspace root files and directories to form the foundation of CabinetKinés.

Specifically, we will:
1. Initialize the monorepo configuration with `pnpm-workspace.yaml`.
2. Configure the root `package.json` to orchestrate build, development, testing, linting, and database operations.
3. Configure the standard environment variable mappings (`.env.example` at the root and template folders).
4. Establish core development workspace configurations including `.gitignore`, `.editorconfig`, and `.nvmrc` (pinned to Node.js 20).
5. Create the directories `apps/web/`, `apps/api/`, and `packages/` with basic placeholder configurations (such as initial minimal `package.json` files for workspace resolution and `.gitkeep` files).
6. Create the base `README.md` containing repository guidelines, folder overview, and build/run scripts.

We must strictly create the structural files and configurations, without writing any application source code or initializing full packages yet (as these are reserved for subsequent setup tasks).

---

## Affected Components

Frontend:
- Directory `apps/web/` will be created.
- A minimal `package.json` for `@cabinet-kines/web` will be initialized to register the workspace.

Backend:
- Directory `apps/api/` will be created.
- A minimal `package.json` for `@cabinet-kines/api` will be initialized to register the workspace.

Database:
- No database or schema configurations will be created in this task (Prisma initialization occurs in TASK-01-03/TASK-01-04).

Infrastructure:
- Root monorepo configuration using `pnpm` workspaces.
- Node.js runtime enforcement (v20) via `.nvmrc`.
- Root package script runner to run frontend and backend apps in parallel during development.

---

## Files To Create

- `pnpm-workspace.yaml` - Defines workspaces packages.
- `package.json` - Root package file orchestrating scripts.
- `.gitignore` - Standard git exclusions file.
- `.nvmrc` - Specifies Node 20 runtime version.
- `.editorconfig` - Maintains editor configuration styling standard.
- `.env.example` - Standardized environment variables reference.
- `README.md` - Getting started documentation.
- `packages/.gitkeep` - Placeholder for future packages.
- `apps/web/package.json` - Base package configuration for `@cabinet-kines/web`.
- `apps/api/package.json` - Base package configuration for `@cabinet-kines/api`.

---

## Files To Modify

- None. (We are initializing the repository from a fresh start, so no existing code requires editing).

---

## Technical Approach

1. **Workspace Root Configuration**:
   Create the workspace configuration `pnpm-workspace.yaml` in the root:
   ```yaml
   packages:
     - 'apps/*'
     - 'packages/*'
   ```
2. **Root Workspace package.json**:
   Create the root package.json specifying the scripts to run the child workspaces in parallel or target specific applications:
   - `dev`: Runs `apps/web` and `apps/api` concurrently.
   - `dev:web` / `dev:api`: Runs individual servers.
   - `build`, `lint`, `test`: Workspace-wide tasks.
   - `db:migrate`, `db:seed`, `db:studio`: Pass-through Prisma scripts targeting the API.
   - `prepare`: Sets up Husky hooks (`husky install`).
3. **Environment Setup**:
   Draft `.env.example` containing configuration templates for JWT, PostgreSQL DB URL, CORS origins, and application environments.
4. **Environment Constraints**:
   Write Node version `20` to `.nvmrc` and enforce engine requirements in the `package.json` (`engines: { "node": ">=20.0.0", "pnpm": ">=8.0.0" }`).
5. **Code Style Configuration**:
   Implement `.editorconfig` to enforce line-endings (`lf`), charset (`utf-8`), indentation (2 spaces), and trailing whitespace trimming.
6. **Sub-App Placeholders**:
   Initialize minimal `package.json` files for `@cabinet-kines/web` and `@cabinet-kines/api` so `pnpm` recognizes them inside the workspace.
7. **Verification**:
   Execute `pnpm install` to build the workspace link map and generate `pnpm-lock.yaml`.

---

## Data Model Changes

Tables, entities, migrations, relationships.
- None in this task.

---

## API Changes

Endpoints, requests, responses.
- None in this task.

---

## UI/UX Changes

Components involved.
- None in this task.

Design consistency.
- None.

Accessibility.
- None.

Responsive behavior.
- None.

---

## Security Considerations

Authentication.
- None.

Authorization.
- None.

Input validation.
- None.

Data protection.
- The `.gitignore` file will exclude `.env` files, production build assets, and operating system metadata (like `.DS_Store`) to prevent sensitive configuration leakages or noise in Git.
- Environment variables in `.env.example` will contain fake dummy values.

---

## Testing Strategy

Unit tests:
- None. (No business logic code is introduced).

Integration tests:
- None.

Manual tests:
- Validate directory presence: Ensure `apps/web/`, `apps/api/`, and `packages/` folders are created.
- Verify workspace configuration: Execute `pnpm recursive list` from the root workspace directory to confirm pnpm successfully resolves `@cabinet-kines/web` and `@cabinet-kines/api`.
- Run dependency resolution: Run `pnpm install` and verify it completes without errors, generating the `pnpm-lock.yaml`.
- Engine validation: Run `node --version` and `pnpm --version` to ensure they comply with the configured engine rules.

---

## Risks

- **Workspaces Detection Issues**: If sub-packages are not configured with a valid `package.json`, pnpm will fail to detect them. We mitigate this by creating valid, minimal `package.json` files for both `@cabinet-kines/web` and `@cabinet-kines/api`.
- **Node & OS Compatibility**: Differences in local macOS environments could lead to locking issues. We pin the Node runtime explicitly to `20` via `.nvmrc` and specify requirements in `engines`.

---

## Questions For CTO

- Are we permitted to initialize git hooks via Husky in this task (as indicated in the `package.json` template setup), or should Husky initialization be deferred until TASK-01-02/TASK-01-03 when actual code linters and formatters are established?
  *(Recommendation: Initialize Husky now with simple placeholder hooks, which can be extended in future tasks).*

---

STATUS:
WAITING_FOR_CTO_APPROVAL
