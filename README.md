# CabinetKinés

CabinetKinés is a multi-tenant SaaS web application localized for the Tunisian market to help physiotherapists manage their daily practices, patient electronic health records (DPI), scheduling, and CNAM-compliant billing.

## Repository Overview

This project is organized as a monorepo managed with `pnpm` workspaces:

```
cabinet-kines/
├── apps/
│   ├── web/                    # Frontend (React + Vite + TS)
│   └── api/                    # Backend (NestJS + Prisma + TS)
├── packages/                   # Shared internal packages
├── .env.example                # Global env example
├── pnpm-workspace.yaml         # Workspaces definition
└── package.json                # Root dependency list and scripts
```

## Getting Started

### Prerequisites

- **Node.js**: `v20.x` or higher (verified via `.nvmrc`)
- **pnpm**: `v8.x` or higher

### Local Setup

1. Install dependencies from the root directory:
   ```bash
   pnpm install
   ```

2. Copy environment variable templates:
   ```bash
   cp apps/web/.env.example apps/web/.env
   cp apps/api/.env.example apps/api/.env
   ```

3. Configure variables appropriately in the `.env` files.

### Available Scripts

Run the following commands in the root directory:

* Run development environment (parallel frontend & backend):
  ```bash
  pnpm dev
  ```
* Run only the frontend:
  ```bash
  pnpm dev:web
  ```
* Run only the backend:
  ```bash
  pnpm dev:api
  ```
* Build all applications:
  ```bash
  pnpm build
  ```
* Lint code quality across all workspaces:
  ```bash
  pnpm lint
  ```
* Run testing suites:
  ```bash
  pnpm test
  ```
