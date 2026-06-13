# SOFTWARE ARCHITECTURE

## CabinetKinés - Technical Architecture Document

**Version:** 1.0  
**Author:** Claude CTO  
**Date:** 2024-01-14  
**Status:** APPROVED

---

## 1. Architecture Overview

### 1.1 System Type

Multi-tenant SaaS web application with responsive design.

### 1.2 Architecture Pattern

Monorepo with separate frontend and backend applications communicating via REST API.

```
┌─────────────────────────────────────────────────────────────┐
│                        CLIENTS                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │   Desktop    │  │    Tablet    │  │    Mobile    │       │
│  │   Browser    │  │   Browser    │  │   Browser    │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      FRONTEND (React SPA)                    │
│                        Vercel Hosting                        │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼ REST API (HTTPS)
┌─────────────────────────────────────────────────────────────┐
│                      BACKEND (NestJS API)                    │
│                       Render Hosting                         │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    DATABASE (PostgreSQL)                     │
│                      Neon Serverless                         │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Technology Stack

### 2.1 Frontend Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| React | 18.x | UI library |
| TypeScript | 5.x | Type safety |
| Vite | 5.x | Build tool |
| Tailwind CSS | 3.x | Styling |
| shadcn/ui | latest | UI components |
| React Router | 6.x | Routing |
| TanStack Query | 5.x | Server state |
| React Hook Form | 7.x | Forms |
| Zod | 3.x | Validation |
| FullCalendar | 6.x | Calendar |
| dnd-kit | 6.x | Drag and drop |
| Lucide React | latest | Icons |
| Axios | 1.x | HTTP client |
| date-fns | 3.x | Date utilities |

### 2.2 Backend Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| Node.js | 20.x LTS | Runtime |
| NestJS | 10.x | Framework |
| TypeScript | 5.x | Type safety |
| Prisma | 5.x | ORM |
| PostgreSQL | 15+ | Database |
| JWT | - | Authentication |
| Passport | 0.7.x | Auth strategies |
| bcrypt | 5.x | Password hashing |
| class-validator | 0.14.x | Validation |
| class-transformer | 0.5.x | Transformation |
| Multer | 1.x | File uploads |
| Helmet | 7.x | Security headers |

### 2.3 Development Tools

| Tool | Purpose |
|------|---------|
| ESLint | Linting |
| Prettier | Formatting |
| Husky | Git hooks |
| Jest/Vitest | Testing |
| Supertest | API testing |

---

## 3. Repository Structure

```
cabinetkinés/
├── apps/
│   ├── web/                    # Frontend application
│   │   ├── public/
│   │   ├── src/
│   │   │   ├── assets/
│   │   │   ├── components/
│   │   │   │   ├── ui/         # shadcn/ui components
│   │   │   │   ├── layout/     # Layout components
│   │   │   │   ├── calendar/   # Calendar components
│   │   │   │   ├── patients/   # Patient components
│   │   │   │   ├── billing/    # Billing components
│   │   │   │   └── common/     # Shared components
│   │   │   ├── hooks/          # Custom hooks
│   │   │   ├── lib/            # Utilities
│   │   │   ├── pages/          # Page components
│   │   │   ├── services/       # API services
│   │   │   ├── stores/         # State management
│   │   │   ├── types/          # TypeScript types
│   │   │   ├── App.tsx
│   │   │   └── main.tsx
│   │   ├── index.html
│   │   ├── tailwind.config.js
│   │   ├── tsconfig.json
│   │   ├── vite.config.ts
│   │   └── package.json
│   │
│   └── api/                    # Backend application
│       ├── prisma/
│       │   ├── schema.prisma
│       │   └── migrations/
│       ├── src/
│       │   ├── auth/           # Auth module
│       │   ├── users/          # Users module
│       │   ├── cabinets/       # Cabinets module
│       │   ├── patients/       # Patients module
│       │   ├── appointments/   # Appointments module
│       │   ├── billing/        # Billing module
│       │   ├── documents/      # Documents module
│       │   ├── common/         # Shared utilities
│       │   │   ├── decorators/
│       │   │   ├── guards/
│       │   │   ├── interceptors/
│       │   │   ├── filters/
│       │   │   └── pipes/
│       │   ├── config/         # Configuration
│       │   ├── app.module.ts
│       │   └── main.ts
│       ├── test/
│       ├── tsconfig.json
│       └── package.json
│
├── packages/                   # Shared packages (optional)
│   └── shared-types/           # Shared TypeScript types
│
├── .env.example
├── .gitignore
├── package.json                # Root package.json
├── pnpm-workspace.yaml
└── README.md
```

---

## 4. Database Architecture

### 4.1 Multi-Tenant Strategy

**Approach:** Shared database with tenant isolation via `cabinet_id`

Every tenant-specific table includes a `cabinet_id` foreign key.

All queries must filter by `cabinet_id` from the authenticated user's context.

### 4.2 Entity Relationship Diagram

```
┌─────────────┐       ┌─────────────────┐
│   Cabinet   │───────│      User       │
│  (Tenant)   │ 1   n │   (Praticien/   │
│             │       │   Secrétaire)   │
└─────────────┘       └─────────────────┘
       │
       │ 1
       │
       ▼ n
┌─────────────┐       ┌─────────────────┐
│   Patient   │───────│   Appointment   │
│             │ 1   n │                 │
└─────────────┘       └─────────────────┘
       │                      │
       │ 1                    │ 1
       │                      │
       ▼ n                    ▼ n
┌─────────────┐       ┌─────────────────┐
│  Evolution  │       │    Payment      │
│   (Notes)   │       │                 │
└─────────────┘       └─────────────────┘
       │
       │ 1
       │
       ▼ n
┌─────────────┐
│  Document   │
│  (Uploads)  │
└─────────────┘
```

### 4.3 Core Tables

#### cabinets

| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| name | VARCHAR(255) | NOT NULL |
| address | TEXT | |
| logo_url | VARCHAR(500) | |
| phone | VARCHAR(20) | |
| email | VARCHAR(255) | |
| opening_hours | JSONB | |
| session_types | JSONB | |
| created_at | TIMESTAMP | NOT NULL |
| updated_at | TIMESTAMP | NOT NULL |

#### users

| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| cabinet_id | UUID | FK → cabinets |
| email | VARCHAR(255) | UNIQUE, NOT NULL |
| password_hash | VARCHAR(255) | NOT NULL |
| first_name | VARCHAR(100) | NOT NULL |
| last_name | VARCHAR(100) | NOT NULL |
| role | ENUM | 'PRATICIEN', 'SECRETAIRE' |
| is_active | BOOLEAN | DEFAULT true |
| last_login | TIMESTAMP | |
| created_at | TIMESTAMP | NOT NULL |
| updated_at | TIMESTAMP | NOT NULL |

#### patients

| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| cabinet_id | UUID | FK → cabinets |
| first_name | VARCHAR(100) | NOT NULL |
| last_name | VARCHAR(100) | NOT NULL |
| birth_date | DATE | |
| phone | VARCHAR(20) | |
| email | VARCHAR(255) | |
| address | TEXT | |
| profession | VARCHAR(100) | |
| cnam_number | VARCHAR(50) | |
| cnam_filiere | VARCHAR(20) | |
| cnam_ceiling | DECIMAL(10,3) | |
| anamnesis | TEXT | |
| initial_evaluation | JSONB | |
| created_at | TIMESTAMP | NOT NULL |
| updated_at | TIMESTAMP | NOT NULL |

#### appointments

| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| cabinet_id | UUID | FK → cabinets |
| patient_id | UUID | FK → patients |
| practitioner_id | UUID | FK → users |
| start_time | TIMESTAMP | NOT NULL |
| end_time | TIMESTAMP | NOT NULL |
| session_type | VARCHAR(100) | NOT NULL |
| status | ENUM | See status list |
| recurrence_group_id | UUID | |
| notes | TEXT | |
| created_at | TIMESTAMP | NOT NULL |
| updated_at | TIMESTAMP | NOT NULL |

**Status ENUM:** `SCHEDULED`, `CONFIRMED`, `WAITING`, `PRESENT`, `ABSENT`, `CANCELLED`

#### evolutions

| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| cabinet_id | UUID | FK → cabinets |
| patient_id | UUID | FK → patients |
| appointment_id | UUID | FK → appointments |
| practitioner_id | UUID | FK → users |
| date | TIMESTAMP | NOT NULL |
| objectives | TEXT | |
| exercises | TEXT | |
| notes | TEXT | |
| pain_level | INTEGER | 0-10 |
| created_at | TIMESTAMP | NOT NULL |
| updated_at | TIMESTAMP | NOT NULL |

#### payments

| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| cabinet_id | UUID | FK → cabinets |
| patient_id | UUID | FK → patients |
| appointment_id | UUID | FK → appointments (nullable) |
| amount | DECIMAL(10,3) | NOT NULL |
| payment_method | ENUM | 'ESPECES', 'CHEQUE', 'CNAM' |
| is_cnam | BOOLEAN | DEFAULT false |
| cnam_reference | VARCHAR(100) | |
| notes | TEXT | |
| payment_date | TIMESTAMP | NOT NULL |
| created_at | TIMESTAMP | NOT NULL |

#### documents

| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| cabinet_id | UUID | FK → cabinets |
| patient_id | UUID | FK → patients |
| file_name | VARCHAR(255) | NOT NULL |
| file_type | VARCHAR(50) | NOT NULL |
| file_url | VARCHAR(500) | NOT NULL |
| file_size | INTEGER | |
| category | ENUM | 'ORDONNANCE', 'IMAGERIE', 'AUTRE' |
| uploaded_by | UUID | FK → users |
| created_at | TIMESTAMP | NOT NULL |

---

## 5. API Architecture

### 5.1 API Design Principles

- RESTful endpoints
- JSON request/response format
- JWT Bearer token authentication
- Consistent error response structure
- Pagination for list endpoints
- Input validation on all endpoints

### 5.2 Base URL Structure

```
Production: https://api.cabinetkinés.tn/v1
Development: http://localhost:3000/v1
```

### 5.3 Authentication Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /auth/register | Register new cabinet |
| POST | /auth/login | User login |
| POST | /auth/refresh | Refresh token |
| POST | /auth/logout | Logout |
| GET | /auth/me | Current user info |

### 5.4 Resource Endpoints

#### Cabinet

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /cabinet | Get current cabinet |
| PATCH | /cabinet | Update cabinet |
| GET | /cabinet/users | List cabinet users |
| POST | /cabinet/users | Create user |
| PATCH | /cabinet/users/:id | Update user |
| DELETE | /cabinet/users/:id | Deactivate user |

#### Patients

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /patients | List patients |
| POST | /patients | Create patient |
| GET | /patients/:id | Get patient |
| PATCH | /patients/:id | Update patient |
| DELETE | /patients/:id | Archive patient |
| GET | /patients/:id/evolutions | Get patient evolutions |
| GET | /patients/:id/appointments | Get patient appointments |
| GET | /patients/:id/payments | Get patient payments |

#### Appointments

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /appointments | List appointments |
| POST | /appointments | Create appointment |
| GET | /appointments/:id | Get appointment |
| PATCH | /appointments/:id | Update appointment |
| DELETE | /appointments/:id | Cancel appointment |
| POST | /appointments/recurring | Create recurring |
| PATCH | /appointments/:id/status | Update status |

#### Evolutions

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /evolutions | List evolutions |
| POST | /evolutions | Create evolution |
| GET | /evolutions/:id | Get evolution |
| PATCH | /evolutions/:id | Update evolution |

#### Payments

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /payments | List payments |
| POST | /payments | Create payment |
| GET | /payments/:id | Get payment |
| GET | /payments/summary | Revenue summary |

### 5.5 Standard Response Format

#### Success Response

```json
{
  "success": true,
  "data": { ... },
  "meta": {
    "page": 1,
    "limit": 20,
    "total": 100
  }
}
```

#### Error Response

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Validation failed",
    "details": [
      { "field": "email", "message": "Invalid email format" }
    ]
  }
}
```

---

## 6. Security Architecture

### 6.1 Authentication Flow

```
┌─────────┐     ┌─────────┐     ┌─────────┐
│ Client  │────▶│   API   │────▶│   DB    │
│         │     │         │     │         │
│ 1. POST │     │ 2. Verify│    │ 3. User │
│ /login  │     │ password │    │  lookup │
│         │◀────│         │◀────│         │
│ 4. JWT  │     │ 5. Sign  │    │         │
│  tokens │     │   JWT    │    │         │
└─────────┘     └─────────┘     └─────────┘
```

### 6.2 Token Strategy

| Token | Lifetime | Storage |
|-------|----------|---------|
| Access Token | 15 minutes | Memory/LocalStorage |
| Refresh Token | 7 days | HttpOnly Cookie |

### 6.3 Authorization Matrix

| Resource | Praticien | Secrétaire |
|----------|-----------|------------|
| Cabinet settings | Full | Read-only |
| Users | Full | None |
| Patients (basic info) | Full | Full |
| Patients (medical) | Full | None |
| Evolutions | Full | None |
| Appointments | Full | Full |
| Payments | Full | Read-only |
| Documents | Full | Read-only |

### 6.4 Security Measures

- HTTPS only
- Password hashing with bcrypt (cost 12)
- Rate limiting on auth endpoints
- Input validation on all endpoints
- SQL injection prevention via Prisma
- XSS prevention via response sanitization
- CORS configuration
- Security headers via Helmet
- Auto-logout after 30 minutes inactivity

---

## 7. Frontend Architecture

### 7.1 Component Hierarchy

```
App
├── AuthProvider
│   ├── ThemeProvider
│   │   ├── QueryClientProvider
│   │   │   ├── RouterProvider
│   │   │   │   ├── PublicLayout
│   │   │   │   │   ├── LoginPage
│   │   │   │   │   └── RegisterPage
│   │   │   │   └── PrivateLayout
│   │   │   │       ├── DashboardPage
│   │   │   │       ├── CalendarPage
│   │   │   │       ├── PatientsPage
│   │   │   │       ├── PatientDetailPage
│   │   │   │       ├── BillingPage
│   │   │   │       └── SettingsPage
```

### 7.2 State Management Strategy

| State Type | Solution |
|------------|----------|
| Server state | TanStack Query |
| Auth state | React Context |
| Theme state | React Context |
| Form state | React Hook Form |
| Local UI state | useState/useReducer |

### 7.3 Routing Structure

```
/                       → Redirect to /dashboard or /login
/login                  → Login page
/register               → Registration page
/dashboard              → Dashboard overview
/calendar               → Appointment calendar
/patients               → Patient list
/patients/:id           → Patient detail
/patients/:id/evolution → Add evolution note
/billing                → Billing & payments
/billing/cnam           → CNAM bordereau (Phase 2)
/settings               → Cabinet settings
/settings/users         → User management
```

### 7.4 Theme System

Tailwind CSS with CSS variables for theming:

```css
:root {
  --background: 0 0% 100%;
  --foreground: 222.2 84% 4.9%;
  --primary: 221.2 83.2% 53.3%;
  /* ... other variables */
}

.dark {
  --background: 222.2 84% 4.9%;
  --foreground: 210 40% 98%;
  /* ... dark mode overrides */
}
```

---

## 8. Infrastructure Architecture

### 8.1 Deployment Topology

```
┌────────────────────────────────────────────────────────┐
│                      VERCEL                            │
│  ┌─────────────────────────────────────────────────┐  │
│  │              Frontend (React SPA)                │  │
│  │              cabinetkinés.tn                     │  │
│  └─────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│                       RENDER                           │
│  ┌─────────────────────────────────────────────────┐  │
│  │              Backend (NestJS API)                │  │
│  │              api.cabinetkinés.tn                 │  │
│  └─────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│                        NEON                            │
│  ┌─────────────────────────────────────────────────┐  │
│  │              PostgreSQL Database                 │  │
│  │              Serverless with autoscaling         │  │
│  └─────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────┘
```

### 8.2 Environment Configuration

| Environment | Frontend | Backend | Database |
|-------------|----------|---------|----------|
| Development | localhost:5173 | localhost:3000 | Local/Neon dev branch |
| Staging | staging.cabinetkinés.tn | api-staging.cabinetkinés.tn | Neon staging branch |
| Production | cabinetkinés.tn | api.cabinetkinés.tn | Neon main branch |

### 8.3 Environment Variables

#### Backend (.env)

```
NODE_ENV=development
PORT=3000
DATABASE_URL=postgresql://...
JWT_SECRET=...
JWT_REFRESH_SECRET=...
JWT_EXPIRES_IN=15m
JWT_REFRESH_EXPIRES_IN=7d
CORS_ORIGINS=http://localhost:5173
```

#### Frontend (.env)

```
VITE_API_URL=http://localhost:3000/v1
VITE_APP_NAME=CabinetKinés
```

---

## 9. Performance Considerations

### 9.1 Backend Optimizations

- Database connection pooling
- Query optimization with proper indexes
- Response compression
- Caching for static data

### 9.2 Frontend Optimizations

- Code splitting per route
- Lazy loading for non-critical components
- Image optimization
- Service worker for offline capability (future)

### 9.3 Database Indexes

Required indexes:

- `appointments(cabinet_id, start_time)`
- `appointments(patient_id)`
- `patients(cabinet_id, last_name, first_name)`
- `payments(cabinet_id, payment_date)`
- `users(email)`

---

## 10. Coding Standards

### 10.1 TypeScript Configuration

Strict mode enabled:

```json
{
  "compilerOptions": {
    "strict": true,
    "noImplicitAny": true,
    "strictNullChecks": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true
  }
}
```

### 10.2 Naming Conventions

| Item | Convention | Example |
|------|------------|---------|
| Files (components) | PascalCase | `PatientCard.tsx` |
| Files (utilities) | kebab-case | `date-utils.ts` |
| Variables | camelCase | `patientName` |
| Constants | SCREAMING_SNAKE | `MAX_FILE_SIZE` |
| Types/Interfaces | PascalCase | `Patient`, `IPatientService` |
| Enums | PascalCase | `AppointmentStatus` |
| Database tables | snake_case | `patient_evolutions` |
| API endpoints | kebab-case | `/patients/:id/evolutions` |

### 10.3 Code Organization Rules

- One component per file
- Export default for React components
- Named exports for utilities
- Barrel exports (index.ts) for modules
- Maximum file length: 300 lines
- Maximum function length: 50 lines

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2024-01-14 | Claude CTO | Initial architecture |
