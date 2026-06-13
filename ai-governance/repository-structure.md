# APPLICATION REPOSITORY STRUCTURE

## CabinetKinés - Repository Initialization Plan

**Version:** 1.0  
**Author:** Claude CTO  
**Date:** 2024-01-14

---

## 1. Repository Overview

### 1.1 Repository Type

Monorepo using pnpm workspaces.

### 1.2 Repository Name

`cabinetkinés` or `cabinet-kines` (ASCII-safe alternative)

### 1.3 Hosting

GitHub (recommended) or GitLab.

---

## 2. Complete Directory Structure

```
cabinet-kines/
│
├── .github/
│   └── workflows/              # CI/CD workflows (future)
│
├── .husky/                     # Git hooks
│   ├── pre-commit
│   └── commit-msg
│
├── apps/
│   │
│   ├── web/                    # Frontend Application
│   │   ├── public/
│   │   │   ├── favicon.ico
│   │   │   └── robots.txt
│   │   │
│   │   ├── src/
│   │   │   ├── assets/
│   │   │   │   ├── images/
│   │   │   │   └── fonts/
│   │   │   │
│   │   │   ├── components/
│   │   │   │   ├── ui/                 # shadcn/ui components
│   │   │   │   │   ├── button.tsx
│   │   │   │   │   ├── input.tsx
│   │   │   │   │   ├── card.tsx
│   │   │   │   │   ├── dialog.tsx
│   │   │   │   │   ├── dropdown-menu.tsx
│   │   │   │   │   ├── form.tsx
│   │   │   │   │   ├── select.tsx
│   │   │   │   │   ├── table.tsx
│   │   │   │   │   ├── toast.tsx
│   │   │   │   │   └── index.ts
│   │   │   │   │
│   │   │   │   ├── layout/
│   │   │   │   │   ├── AppLayout.tsx
│   │   │   │   │   ├── Sidebar.tsx
│   │   │   │   │   ├── Header.tsx
│   │   │   │   │   ├── MobileNav.tsx
│   │   │   │   │   └── index.ts
│   │   │   │   │
│   │   │   │   ├── common/
│   │   │   │   │   ├── LoadingSpinner.tsx
│   │   │   │   │   ├── ErrorBoundary.tsx
│   │   │   │   │   ├── EmptyState.tsx
│   │   │   │   │   ├── ConfirmDialog.tsx
│   │   │   │   │   ├── PageHeader.tsx
│   │   │   │   │   └── index.ts
│   │   │   │   │
│   │   │   │   ├── auth/
│   │   │   │   │   ├── LoginForm.tsx
│   │   │   │   │   ├── RegisterForm.tsx
│   │   │   │   │   ├── ProtectedRoute.tsx
│   │   │   │   │   └── index.ts
│   │   │   │   │
│   │   │   │   ├── calendar/
│   │   │   │   │   ├── Calendar.tsx
│   │   │   │   │   ├── AppointmentCard.tsx
│   │   │   │   │   ├── AppointmentModal.tsx
│   │   │   │   │   ├── RecurringModal.tsx
│   │   │   │   │   └── index.ts
│   │   │   │   │
│   │   │   │   ├── patients/
│   │   │   │   │   ├── PatientCard.tsx
│   │   │   │   │   ├── PatientForm.tsx
│   │   │   │   │   ├── PatientSearch.tsx
│   │   │   │   │   ├── EvolutionForm.tsx
│   │   │   │   │   ├── EvolutionList.tsx
│   │   │   │   │   └── index.ts
│   │   │   │   │
│   │   │   │   ├── billing/
│   │   │   │   │   ├── PaymentForm.tsx
│   │   │   │   │   ├── PaymentList.tsx
│   │   │   │   │   ├── RevenueCard.tsx
│   │   │   │   │   └── index.ts
│   │   │   │   │
│   │   │   │   └── settings/
│   │   │   │       ├── CabinetForm.tsx
│   │   │   │       ├── UserForm.tsx
│   │   │   │       ├── UserList.tsx
│   │   │   │       ├── SessionTypeForm.tsx
│   │   │   │       └── index.ts
│   │   │   │
│   │   │   ├── hooks/
│   │   │   │   ├── useAuth.ts
│   │   │   │   ├── useTheme.ts
│   │   │   │   ├── useDebounce.ts
│   │   │   │   ├── useMediaQuery.ts
│   │   │   │   └── index.ts
│   │   │   │
│   │   │   ├── lib/
│   │   │   │   ├── api.ts               # Axios client
│   │   │   │   ├── utils.ts             # shadcn cn() utility
│   │   │   │   ├── date.ts              # Date formatting
│   │   │   │   ├── currency.ts          # Currency formatting
│   │   │   │   └── validation.ts        # Zod schemas
│   │   │   │
│   │   │   ├── pages/
│   │   │   │   ├── auth/
│   │   │   │   │   ├── LoginPage.tsx
│   │   │   │   │   └── RegisterPage.tsx
│   │   │   │   │
│   │   │   │   ├── dashboard/
│   │   │   │   │   └── DashboardPage.tsx
│   │   │   │   │
│   │   │   │   ├── calendar/
│   │   │   │   │   └── CalendarPage.tsx
│   │   │   │   │
│   │   │   │   ├── patients/
│   │   │   │   │   ├── PatientsPage.tsx
│   │   │   │   │   └── PatientDetailPage.tsx
│   │   │   │   │
│   │   │   │   ├── billing/
│   │   │   │   │   └── BillingPage.tsx
│   │   │   │   │
│   │   │   │   ├── settings/
│   │   │   │   │   ├── SettingsPage.tsx
│   │   │   │   │   └── UsersPage.tsx
│   │   │   │   │
│   │   │   │   └── errors/
│   │   │   │       └── NotFoundPage.tsx
│   │   │   │
│   │   │   ├── providers/
│   │   │   │   ├── AuthProvider.tsx
│   │   │   │   ├── ThemeProvider.tsx
│   │   │   │   └── QueryProvider.tsx
│   │   │   │
│   │   │   ├── services/
│   │   │   │   ├── auth.service.ts
│   │   │   │   ├── cabinet.service.ts
│   │   │   │   ├── patient.service.ts
│   │   │   │   ├── appointment.service.ts
│   │   │   │   ├── evolution.service.ts
│   │   │   │   ├── payment.service.ts
│   │   │   │   └── user.service.ts
│   │   │   │
│   │   │   ├── types/
│   │   │   │   ├── auth.types.ts
│   │   │   │   ├── cabinet.types.ts
│   │   │   │   ├── patient.types.ts
│   │   │   │   ├── appointment.types.ts
│   │   │   │   ├── evolution.types.ts
│   │   │   │   ├── payment.types.ts
│   │   │   │   ├── user.types.ts
│   │   │   │   └── api.types.ts
│   │   │   │
│   │   │   ├── App.tsx
│   │   │   ├── main.tsx
│   │   │   └── index.css
│   │   │
│   │   ├── .env.example
│   │   ├── .eslintrc.cjs
│   │   ├── .prettierrc
│   │   ├── components.json            # shadcn/ui config
│   │   ├── index.html
│   │   ├── package.json
│   │   ├── postcss.config.js
│   │   ├── tailwind.config.js
│   │   ├── tsconfig.json
│   │   ├── tsconfig.node.json
│   │   └── vite.config.ts
│   │
│   └── api/                    # Backend Application
│       ├── prisma/
│       │   ├── schema.prisma
│       │   ├── migrations/
│       │   └── seed.ts
│       │
│       ├── src/
│       │   ├── auth/
│       │   │   ├── auth.controller.ts
│       │   │   ├── auth.service.ts
│       │   │   ├── auth.module.ts
│       │   │   ├── dto/
│       │   │   │   ├── login.dto.ts
│       │   │   │   ├── register.dto.ts
│       │   │   │   └── refresh.dto.ts
│       │   │   ├── guards/
│       │   │   │   ├── jwt.guard.ts
│       │   │   │   └── roles.guard.ts
│       │   │   ├── strategies/
│       │   │   │   ├── jwt.strategy.ts
│       │   │   │   └── jwt-refresh.strategy.ts
│       │   │   └── decorators/
│       │   │       ├── current-user.decorator.ts
│       │   │       └── roles.decorator.ts
│       │   │
│       │   ├── users/
│       │   │   ├── users.controller.ts
│       │   │   ├── users.service.ts
│       │   │   ├── users.module.ts
│       │   │   └── dto/
│       │   │       ├── create-user.dto.ts
│       │   │       └── update-user.dto.ts
│       │   │
│       │   ├── cabinets/
│       │   │   ├── cabinets.controller.ts
│       │   │   ├── cabinets.service.ts
│       │   │   ├── cabinets.module.ts
│       │   │   └── dto/
│       │   │       └── update-cabinet.dto.ts
│       │   │
│       │   ├── patients/
│       │   │   ├── patients.controller.ts
│       │   │   ├── patients.service.ts
│       │   │   ├── patients.module.ts
│       │   │   └── dto/
│       │   │       ├── create-patient.dto.ts
│       │   │       ├── update-patient.dto.ts
│       │   │       └── search-patient.dto.ts
│       │   │
│       │   ├── appointments/
│       │   │   ├── appointments.controller.ts
│       │   │   ├── appointments.service.ts
│       │   │   ├── appointments.module.ts
│       │   │   └── dto/
│       │   │       ├── create-appointment.dto.ts
│       │   │       ├── update-appointment.dto.ts
│       │   │       └── recurring-appointment.dto.ts
│       │   │
│       │   ├── evolutions/
│       │   │   ├── evolutions.controller.ts
│       │   │   ├── evolutions.service.ts
│       │   │   ├── evolutions.module.ts
│       │   │   └── dto/
│       │   │       ├── create-evolution.dto.ts
│       │   │       └── update-evolution.dto.ts
│       │   │
│       │   ├── payments/
│       │   │   ├── payments.controller.ts
│       │   │   ├── payments.service.ts
│       │   │   ├── payments.module.ts
│       │   │   └── dto/
│       │   │       ├── create-payment.dto.ts
│       │   │       └── payment-summary.dto.ts
│       │   │
│       │   ├── documents/              # Phase 2
│       │   │   └── .gitkeep
│       │   │
│       │   ├── common/
│       │   │   ├── decorators/
│       │   │   │   └── api-paginated.decorator.ts
│       │   │   ├── filters/
│       │   │   │   └── http-exception.filter.ts
│       │   │   ├── interceptors/
│       │   │   │   ├── transform.interceptor.ts
│       │   │   │   └── logging.interceptor.ts
│       │   │   ├── pipes/
│       │   │   │   └── parse-uuid.pipe.ts
│       │   │   └── dto/
│       │   │       └── pagination.dto.ts
│       │   │
│       │   ├── config/
│       │   │   ├── configuration.ts
│       │   │   └── validation.ts
│       │   │
│       │   ├── prisma/
│       │   │   ├── prisma.service.ts
│       │   │   └── prisma.module.ts
│       │   │
│       │   ├── app.module.ts
│       │   └── main.ts
│       │
│       ├── test/
│       │   ├── app.e2e-spec.ts
│       │   └── jest-e2e.json
│       │
│       ├── .env.example
│       ├── .eslintrc.js
│       ├── .prettierrc
│       ├── nest-cli.json
│       ├── package.json
│       ├── tsconfig.json
│       └── tsconfig.build.json
│
├── packages/                   # Shared packages (optional, future)
│   └── .gitkeep
│
├── .editorconfig
├── .env.example
├── .gitignore
├── .nvmrc
├── package.json                # Root workspace package.json
├── pnpm-lock.yaml
├── pnpm-workspace.yaml
└── README.md
```

---

## 3. Root Configuration Files

### 3.1 pnpm-workspace.yaml

```yaml
packages:
  - 'apps/*'
  - 'packages/*'
```

### 3.2 Root package.json

```json
{
  "name": "cabinet-kines",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "pnpm --parallel --filter './apps/*' run dev",
    "dev:web": "pnpm --filter @cabinet-kines/web run dev",
    "dev:api": "pnpm --filter @cabinet-kines/api run start:dev",
    "build": "pnpm --parallel --filter './apps/*' run build",
    "build:web": "pnpm --filter @cabinet-kines/web run build",
    "build:api": "pnpm --filter @cabinet-kines/api run build",
    "lint": "pnpm --parallel --filter './apps/*' run lint",
    "test": "pnpm --parallel --filter './apps/*' run test",
    "db:migrate": "pnpm --filter @cabinet-kines/api run prisma:migrate",
    "db:seed": "pnpm --filter @cabinet-kines/api run prisma:seed",
    "db:studio": "pnpm --filter @cabinet-kines/api run prisma:studio",
    "prepare": "husky install"
  },
  "devDependencies": {
    "husky": "^8.0.0"
  },
  "engines": {
    "node": ">=20.0.0",
    "pnpm": ">=8.0.0"
  }
}
```

### 3.3 .gitignore

```gitignore
# Dependencies
node_modules
.pnpm-store

# Build output
dist
build
.next

# Environment
.env
.env.local
.env.*.local

# IDE
.idea
.vscode
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Logs
logs
*.log
npm-debug.log*
pnpm-debug.log*

# Test coverage
coverage

# Prisma
apps/api/prisma/*.db
apps/api/prisma/*.db-journal

# Misc
*.tgz
.turbo
```

### 3.4 .nvmrc

```
20
```

### 3.5 .editorconfig

```editorconfig
root = true

[*]
charset = utf-8
end_of_line = lf
indent_size = 2
indent_style = space
insert_final_newline = true
trim_trailing_whitespace = true

[*.md]
trim_trailing_whitespace = false
```

---

## 4. Initialization Commands

### Step 1: Create Repository

```bash
mkdir cabinet-kines
cd cabinet-kines
git init
```

### Step 2: Create Root Files

```bash
# Create root configuration files
touch pnpm-workspace.yaml
touch package.json
touch .gitignore
touch .nvmrc
touch .editorconfig
touch README.md
```

### Step 3: Create Directory Structure

```bash
# Create apps directories
mkdir -p apps/web/src
mkdir -p apps/web/public
mkdir -p apps/api/src
mkdir -p apps/api/prisma
mkdir -p apps/api/test

# Create packages directory (for future shared types)
mkdir -p packages
touch packages/.gitkeep
```

### Step 4: Initialize Frontend

```bash
cd apps/web
pnpm create vite . --template react-ts
# Follow prompts, overwrite existing files
pnpm install

# Add Tailwind CSS
pnpm add -D tailwindcss postcss autoprefixer
npx tailwindcss init -p

# Add shadcn/ui
npx shadcn-ui@latest init
# Follow prompts for configuration

# Add dependencies
pnpm add react-router-dom @tanstack/react-query axios react-hook-form @hookform/resolvers zod lucide-react @fullcalendar/react @fullcalendar/daygrid @fullcalendar/timegrid @fullcalendar/interaction date-fns

# Add dev dependencies
pnpm add -D @types/node
```

### Step 5: Initialize Backend

```bash
cd apps/api
pnpm add @nestjs/core @nestjs/common @nestjs/platform-express @nestjs/config @nestjs/passport @nestjs/jwt passport passport-jwt bcrypt class-validator class-transformer @prisma/client helmet

pnpm add -D @nestjs/cli @nestjs/schematics @nestjs/testing typescript @types/node @types/express @types/passport-jwt @types/bcrypt prisma ts-node ts-loader tsconfig-paths jest @types/jest ts-jest supertest @types/supertest eslint @typescript-eslint/parser @typescript-eslint/eslint-plugin prettier eslint-config-prettier eslint-plugin-prettier
```

### Step 6: Initialize Prisma

```bash
cd apps/api
npx prisma init
# Configure DATABASE_URL in .env
# Create schema.prisma based on architecture.md
```

### Step 7: Install Root Dependencies

```bash
cd ../..  # Back to root
pnpm install
pnpm add -D husky
npx husky install
```

---

## 5. Environment Configuration

### Frontend (.env.example)

```env
VITE_API_URL=http://localhost:3000/v1
VITE_APP_NAME=CabinetKinés
```

### Backend (.env.example)

```env
# Application
NODE_ENV=development
PORT=3000

# Database
DATABASE_URL="postgresql://user:password@localhost:5432/cabinet_kines?schema=public"

# JWT
JWT_SECRET=your-super-secret-key-change-in-production
JWT_REFRESH_SECRET=your-refresh-secret-key-change-in-production
JWT_EXPIRES_IN=15m
JWT_REFRESH_EXPIRES_IN=7d

# CORS
CORS_ORIGINS=http://localhost:5173
```

---

## 6. Package Naming Convention

| Package | Name |
|---------|------|
| Root | `cabinet-kines` |
| Frontend | `@cabinet-kines/web` |
| Backend | `@cabinet-kines/api` |
| Shared Types | `@cabinet-kines/shared-types` (future) |

---

## 7. Development Workflow

### Local Development

```bash
# Start all apps in parallel
pnpm dev

# Start only frontend
pnpm dev:web

# Start only backend
pnpm dev:api

# Database operations
pnpm db:migrate    # Run migrations
pnpm db:seed       # Seed development data
pnpm db:studio     # Open Prisma Studio
```

### Testing

```bash
# Run all tests
pnpm test

# Run specific app tests
pnpm --filter @cabinet-kines/web test
pnpm --filter @cabinet-kines/api test
```

### Building

```bash
# Build all apps
pnpm build

# Build specific app
pnpm build:web
pnpm build:api
```

---

## 8. Git Workflow

### Branch Strategy

| Branch | Purpose |
|--------|---------|
| `main` | Production-ready code |
| `develop` | Integration branch |
| `feature/*` | New features |
| `fix/*` | Bug fixes |
| `release/*` | Release preparation |

### Commit Convention

Use conventional commits:

```
feat: add patient search functionality
fix: correct date formatting in calendar
docs: update README with setup instructions
refactor: simplify authentication flow
test: add unit tests for payment service
chore: update dependencies
```

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2024-01-14 | Claude CTO | Initial repository structure |
