# DEVELOPMENT PHASES

## CabinetKinés - Development Roadmap

**Version:** 1.0  
**Author:** Claude CTO  
**Date:** 2024-01-14

---

## Overview

The project is divided into 3 major phases following the PRD roadmap:

| Phase | Name | Duration | Status |
|-------|------|----------|--------|
| Phase 1 | MVP | 8-10 weeks | PENDING |
| Phase 2 | Tunisia Localization | 4-6 weeks | LOCKED |
| Phase 3 | SaaS Scalability | TBD | LOCKED |

---

# PHASE 1: MVP (Minimum Viable Product)

## Objective

Deliver a functional application with core features:
- Authentication & Account Management
- Interactive Calendar
- Patient Records
- Basic Billing

## Duration Estimate

8-10 weeks

---

## PHASE-01: Foundation & Infrastructure

### Objective
Set up the project foundation, tooling, and basic infrastructure.

### Duration
1 week

### Tasks

#### TASK-01-01: Repository Initialization
**Priority:** CRITICAL  
**Complexity:** LOW  
**Estimated Duration:** 2 hours

**Scope:**
- Initialize monorepo structure with pnpm
- Configure pnpm-workspace.yaml
- Create apps/web and apps/api directories
- Initialize package.json files
- Configure .gitignore
- Create README.md

**Deliverables:**
- Working monorepo structure
- All package.json files configured
- Git repository initialized

---

#### TASK-01-02: Frontend Project Setup
**Priority:** CRITICAL  
**Complexity:** LOW  
**Estimated Duration:** 3 hours

**Scope:**
- Initialize Vite + React + TypeScript project
- Configure Tailwind CSS
- Set up shadcn/ui
- Configure ESLint + Prettier
- Set up path aliases
- Create basic folder structure
- Configure environment variables

**Deliverables:**
- Running frontend dev server
- Tailwind configured
- shadcn/ui components available
- Linting working

**Dependencies:** TASK-01-01

---

#### TASK-01-03: Backend Project Setup
**Priority:** CRITICAL  
**Complexity:** LOW  
**Estimated Duration:** 3 hours

**Scope:**
- Initialize NestJS project with TypeScript
- Configure Prisma
- Set up ESLint + Prettier
- Configure environment variables
- Set up Helmet for security headers
- Configure CORS

**Deliverables:**
- Running backend dev server
- Prisma configured
- Basic health endpoint working

**Dependencies:** TASK-01-01

---

#### TASK-01-04: Database Schema Implementation
**Priority:** CRITICAL  
**Complexity:** MEDIUM  
**Estimated Duration:** 4 hours

**Scope:**
- Create Prisma schema based on architecture.md
- Define all entities: Cabinet, User, Patient, Appointment, Evolution, Payment, Document
- Configure relationships
- Create initial migration
- Seed script for development data

**Deliverables:**
- Complete Prisma schema
- Migration files
- Seed script
- Database running locally or on Neon dev branch

**Dependencies:** TASK-01-03

---

## PHASE-02: Authentication & User Management

### Objective
Implement secure authentication and user management system.

### Duration
1.5 weeks

### Tasks

#### TASK-02-01: Authentication Backend
**Priority:** CRITICAL  
**Complexity:** HIGH  
**Estimated Duration:** 8 hours

**Scope:**
- Implement JWT authentication with Passport
- Create auth module (register, login, logout, refresh)
- Password hashing with bcrypt
- Access & refresh token handling
- Auth guards for protected routes
- Rate limiting on auth endpoints

**Deliverables:**
- Working /auth/register endpoint
- Working /auth/login endpoint
- Working /auth/refresh endpoint
- Working /auth/logout endpoint
- JWT guard protecting routes
- Unit tests for auth service

**Dependencies:** TASK-01-04

---

#### TASK-02-02: User Management Backend
**Priority:** HIGH  
**Complexity:** MEDIUM  
**Estimated Duration:** 4 hours

**Scope:**
- Create users module
- CRUD operations for users
- Role-based access (Praticien/Secrétaire)
- User deactivation (soft delete)
- Password change endpoint

**Deliverables:**
- User CRUD endpoints
- Role management
- Unit tests

**Dependencies:** TASK-02-01

---

#### TASK-02-03: Cabinet Management Backend
**Priority:** HIGH  
**Complexity:** MEDIUM  
**Estimated Duration:** 4 hours

**Scope:**
- Create cabinets module
- Cabinet profile CRUD
- Session types configuration
- Opening hours configuration

**Deliverables:**
- Cabinet profile endpoints
- Configuration endpoints
- Unit tests

**Dependencies:** TASK-02-01

---

#### TASK-02-04: Authentication Frontend
**Priority:** CRITICAL  
**Complexity:** MEDIUM  
**Estimated Duration:** 8 hours

**Scope:**
- Create AuthContext provider
- Login page with form validation
- Registration page (cabinet + first user)
- Protected route wrapper
- Token management (storage, refresh, auto-logout)
- API client configuration with interceptors

**Deliverables:**
- Login page
- Registration page
- Auth context
- Protected routing
- Axios client configured

**Dependencies:** TASK-01-02, TASK-02-01

---

#### TASK-02-05: User Management Frontend
**Priority:** HIGH  
**Complexity:** MEDIUM  
**Estimated Duration:** 6 hours

**Scope:**
- Settings page layout
- User list component
- User creation form
- User edit modal
- Role selection
- User deactivation

**Deliverables:**
- Settings/Users page
- User CRUD UI
- Form validation

**Dependencies:** TASK-02-04, TASK-02-02

---

#### TASK-02-06: Cabinet Settings Frontend
**Priority:** MEDIUM  
**Complexity:** LOW  
**Estimated Duration:** 4 hours

**Scope:**
- Cabinet profile form
- Logo upload (UI only, Phase 2 for full implementation)
- Session types configuration UI
- Opening hours configuration UI

**Deliverables:**
- Cabinet settings page
- Profile form
- Configuration forms

**Dependencies:** TASK-02-04, TASK-02-03

---

## PHASE-03: Patient Management

### Objective
Implement digital patient records (Dossier Patient Informatisé).

### Duration
1.5 weeks

### Tasks

#### TASK-03-01: Patient Module Backend
**Priority:** CRITICAL  
**Complexity:** MEDIUM  
**Estimated Duration:** 6 hours

**Scope:**
- Create patients module
- Patient CRUD endpoints
- Search and filtering
- Pagination
- Authorization (Secrétaire cannot see medical data)

**Deliverables:**
- Patient endpoints
- Search functionality
- Pagination
- Authorization rules
- Unit tests

**Dependencies:** TASK-02-01

---

#### TASK-03-02: Evolution Notes Backend
**Priority:** HIGH  
**Complexity:** MEDIUM  
**Estimated Duration:** 4 hours

**Scope:**
- Create evolutions module
- Evolution CRUD endpoints
- Link to patient and appointment
- Pain scale tracking

**Deliverables:**
- Evolution endpoints
- Linked queries
- Unit tests

**Dependencies:** TASK-03-01

---

#### TASK-03-03: Patient List Frontend
**Priority:** CRITICAL  
**Complexity:** MEDIUM  
**Estimated Duration:** 6 hours

**Scope:**
- Patients page layout
- Patient list with search
- Patient card component
- Add patient modal
- Pagination controls
- Loading states and error handling

**Deliverables:**
- Patients list page
- Search functionality
- Add patient form
- Responsive design

**Dependencies:** TASK-02-04, TASK-03-01

---

#### TASK-03-04: Patient Detail Frontend
**Priority:** CRITICAL  
**Complexity:** HIGH  
**Estimated Duration:** 8 hours

**Scope:**
- Patient detail page layout
- Personal information section
- Medical information section (anamnesis, initial evaluation)
- Evolution notes list
- Appointment history section
- Edit patient form
- Tab navigation

**Deliverables:**
- Patient detail page
- All sections implemented
- Edit functionality
- Responsive design

**Dependencies:** TASK-03-03, TASK-03-02

---

#### TASK-03-05: Evolution Notes Frontend
**Priority:** HIGH  
**Complexity:** MEDIUM  
**Estimated Duration:** 4 hours

**Scope:**
- Add evolution modal/page
- Evolution form (objectives, exercises, notes, pain level)
- Evolution list on patient detail
- Quick add from appointment

**Deliverables:**
- Evolution form
- Evolution display
- Link from appointments

**Dependencies:** TASK-03-04

---

## PHASE-04: Appointment Calendar

### Objective
Implement interactive appointment scheduling with drag-and-drop.

### Duration
2 weeks

### Tasks

#### TASK-04-01: Appointment Module Backend
**Priority:** CRITICAL  
**Complexity:** HIGH  
**Estimated Duration:** 8 hours

**Scope:**
- Create appointments module
- Appointment CRUD endpoints
- Date range queries
- Status management
- Conflict detection
- Recurring appointment creation

**Deliverables:**
- Appointment endpoints
- Date queries
- Status transitions
- Recurring logic
- Unit tests

**Dependencies:** TASK-03-01

---

#### TASK-04-02: Calendar View Frontend
**Priority:** CRITICAL  
**Complexity:** HIGH  
**Estimated Duration:** 12 hours

**Scope:**
- FullCalendar integration
- Day/Week/Month views
- Color coding by status
- Appointment display
- View switching
- Navigation controls
- Loading states

**Deliverables:**
- Calendar page
- All three views
- Status colors
- Responsive design

**Dependencies:** TASK-02-04, TASK-04-01

---

#### TASK-04-03: Appointment Management Frontend
**Priority:** CRITICAL  
**Complexity:** HIGH  
**Estimated Duration:** 8 hours

**Scope:**
- Add appointment modal
- Patient selector
- Session type selector
- Time slot selection
- Status management
- Edit appointment modal
- Delete/cancel confirmation

**Deliverables:**
- Appointment forms
- Patient search in modal
- All CRUD operations

**Dependencies:** TASK-04-02

---

#### TASK-04-04: Drag-and-Drop Implementation
**Priority:** HIGH  
**Complexity:** HIGH  
**Estimated Duration:** 6 hours

**Scope:**
- Enable FullCalendar drag-and-drop
- Reschedule with drag
- Conflict validation
- Visual feedback
- Undo option

**Deliverables:**
- Drag-and-drop working
- Conflict handling
- User feedback

**Dependencies:** TASK-04-03

---

#### TASK-04-05: Recurring Appointments
**Priority:** HIGH  
**Complexity:** MEDIUM  
**Estimated Duration:** 6 hours

**Scope:**
- Recurring appointment form
- Number of sessions (up to 15)
- Frequency selection
- Conflict preview
- Batch creation

**Deliverables:**
- Recurring appointment UI
- Batch creation working
- Conflict handling

**Dependencies:** TASK-04-03

---

## PHASE-05: Basic Billing

### Objective
Implement payment tracking and basic financial features.

### Duration
1.5 weeks

### Tasks

#### TASK-05-01: Payment Module Backend
**Priority:** HIGH  
**Complexity:** MEDIUM  
**Estimated Duration:** 6 hours

**Scope:**
- Create payments module
- Payment CRUD endpoints
- Payment methods (Espèces, Chèque)
- Link to patient and appointment
- Balance calculation
- Revenue summary endpoint

**Deliverables:**
- Payment endpoints
- Balance tracking
- Revenue queries
- Unit tests

**Dependencies:** TASK-04-01

---

#### TASK-05-02: Payment Management Frontend
**Priority:** HIGH  
**Complexity:** MEDIUM  
**Estimated Duration:** 6 hours

**Scope:**
- Billing page layout
- Payment list with filters
- Add payment modal
- Payment from appointment
- Patient balance display

**Deliverables:**
- Billing page
- Payment CRUD UI
- Filtering

**Dependencies:** TASK-02-04, TASK-05-01

---

#### TASK-05-03: Financial Dashboard
**Priority:** MEDIUM  
**Complexity:** MEDIUM  
**Estimated Duration:** 6 hours

**Scope:**
- Dashboard summary cards
- Revenue by period (day/week/month)
- Revenue by payment method
- Simple charts (optional)
- Date range selector

**Deliverables:**
- Dashboard page
- Summary statistics
- Period filtering

**Dependencies:** TASK-05-02

---

#### TASK-05-04: Quick Payment Flow
**Priority:** MEDIUM  
**Complexity:** LOW  
**Estimated Duration:** 4 hours

**Scope:**
- One-click payment from appointment
- "Mark present + generate payment" button
- Quick payment modal
- Balance update feedback

**Deliverables:**
- Quick payment from calendar
- Streamlined workflow

**Dependencies:** TASK-05-02, TASK-04-03

---

## PHASE-06: Layout & Polish

### Objective
Finalize UI/UX, theming, and overall application polish.

### Duration
1 week

### Tasks

#### TASK-06-01: Application Layout
**Priority:** CRITICAL  
**Complexity:** MEDIUM  
**Estimated Duration:** 6 hours

**Scope:**
- Main application layout
- Sidebar navigation
- Header with user menu
- Mobile responsive navigation
- Breadcrumbs (optional)

**Deliverables:**
- Complete layout
- Responsive navigation
- User menu

**Dependencies:** TASK-02-04

---

#### TASK-06-02: Theme System
**Priority:** HIGH  
**Complexity:** MEDIUM  
**Estimated Duration:** 4 hours

**Scope:**
- Dark/light theme toggle
- Theme context
- CSS variables setup
- Persist preference
- System preference detection

**Deliverables:**
- Working theme toggle
- Persisted preference
- All components themed

**Dependencies:** TASK-06-01

---

#### TASK-06-03: Error Handling & Loading States
**Priority:** HIGH  
**Complexity:** LOW  
**Estimated Duration:** 4 hours

**Scope:**
- Global error boundary
- Error toast notifications
- Loading skeletons
- Empty state components
- 404 page

**Deliverables:**
- Error handling throughout
- Loading indicators
- Empty states

**Dependencies:** TASK-06-01

---

#### TASK-06-04: French Localization
**Priority:** HIGH  
**Complexity:** LOW  
**Estimated Duration:** 3 hours

**Scope:**
- All UI text in French
- Date formatting (DD/MM/YYYY)
- Number formatting (comma decimal)
- Currency formatting (DT)

**Deliverables:**
- French UI
- Proper formatting

**Dependencies:** All UI tasks

---

#### TASK-06-05: Final Integration Testing
**Priority:** CRITICAL  
**Complexity:** MEDIUM  
**Estimated Duration:** 8 hours

**Scope:**
- End-to-end testing of all flows
- Cross-browser testing
- Mobile responsiveness testing
- Performance checks
- Bug fixes

**Deliverables:**
- Test reports
- All critical bugs fixed
- Ready for user testing

**Dependencies:** All Phase 1 tasks

---

# PHASE 2: Tunisia Localization (LOCKED)

## Objective

Add Tunisia-specific features, primarily CNAM integration.

## Duration Estimate

4-6 weeks

## Tasks Preview

- TASK-07-01: CNAM Data Model Enhancement
- TASK-07-02: CNAM Patient Fields
- TASK-07-03: CNAM Payment Integration
- TASK-07-04: Bordereau Generation
- TASK-07-05: Bordereau Print View
- TASK-08-01: Document Upload Backend
- TASK-08-02: Document Storage (Cloud)
- TASK-08-03: Document Management UI
- TASK-09-01: Advanced Financial Reports
- TASK-09-02: Export Functionality

---

# PHASE 3: SaaS Scalability (LOCKED)

## Objective

Scale the platform for growth and add patient-facing features.

## Duration Estimate

TBD

## Tasks Preview

- SMS Integration (Tunisms/WinSMS)
- Patient Portal
- Online Booking
- Expense Management
- Net Profit Calculation
- Subscription Management

---

## Task Status Legend

| Status | Description |
|--------|-------------|
| PENDING | Not started, waiting for previous tasks |
| IN_PROGRESS | Currently being implemented |
| UNDER_REVIEW | Implementation complete, awaiting CTO review |
| APPROVED | Reviewed and approved by CTO |
| REJECTED | Requires corrections |
| BLOCKED | Cannot proceed due to external dependency |

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2024-01-14 | Claude CTO | Initial phase planning |
