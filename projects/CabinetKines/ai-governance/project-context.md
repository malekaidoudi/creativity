# PROJECT CONTEXT

## Operational Summary for AI Agents

This document is the central reference for understanding the CabinetKinés project. All AI agents must read this document before performing any action.

---

## Project Identity

**PROJECT NAME:** CabinetKinés

**PROJECT TYPE:** Multi-Tenant SaaS Web Application

**DOMAIN:** Healthcare - Physiotherapy Practice Management

**TARGET MARKET:** Tunisia

**LANGUAGE:** French (UI and business logic)

---

## Business Context

### Problem Statement

Physiotherapists in Tunisia lack a modern, localized software solution to manage their daily operations. Current challenges include:

- Manual appointment scheduling
- Paper-based patient records
- Complex CNAM (national health insurance) billing procedures
- No centralized financial tracking
- Time-consuming administrative tasks

### Solution

CabinetKinés is a web-based SaaS application that centralizes:

- Appointment scheduling with drag-and-drop calendar
- Digital patient records (DPI - Dossier Patient Informatisé)
- Billing including Tunisia-specific CNAM integration
- Financial dashboard and revenue tracking

### Target Users

| Role | Access Level | Primary Functions |
|------|-------------|-------------------|
| **Praticien** (Practitioner) | Full access | All features including medical notes |
| **Secrétaire** (Secretary) | Limited access | Calendar, reception, no medical notes |
| **Patient** | Future (Phase 3) | Online booking |

---

## Technical Context

### Stack Overview

| Layer | Technology | Rationale |
|-------|------------|-----------|
| **Frontend** | React + Vite + TypeScript | Modern, fast build, type safety |
| **Styling** | Tailwind CSS + shadcn/ui | Rapid UI development, consistency |
| **Backend** | Node.js + NestJS | Scalable, structured, TypeScript |
| **Database** | PostgreSQL | Relational data, complex queries |
| **Auth** | JWT + bcrypt | Secure, stateless |
| **Hosting** | Vercel (FE) + Render (BE) + Neon (DB) | Cost-effective serverless |

### Multi-Tenant Architecture

- Tenant isolation via `cabinet_id` in all tables
- Row-Level Security (RLS) enforced
- Each cabinet (practice) is an isolated tenant

### Security Requirements (Healthcare Data)

- HTTPS/SSL encryption in transit
- Database encryption at rest
- Auto-logout after inactivity
- Daily automated backups
- Role-based access control (RBAC)

---

## Business Rules Summary

### Appointments

- Status codes: `SCHEDULED`, `CONFIRMED`, `WAITING`, `PRESENT`, `ABSENT`, `CANCELLED`
- Recurring appointments: Up to 15 sessions from single prescription
- Drag-and-drop rescheduling

### Billing

- Payment methods: Cash (`ESPECES`), Check (`CHEQUE`), CNAM
- CNAM-specific fields: Filière number, ceiling amount
- Bordereau generation for CNAM submission
- Partial payments and balance tracking (`reliquat`)

### Patient Records

- Personal info: Name, age, phone, profession
- Medical: Anamnesis, initial evaluation, pain scale
- Evolution notes per session
- Document storage: Prescriptions, imaging reports

---

## Tunisia-Specific Requirements

### CNAM Integration

- Checkbox to indicate CNAM coverage
- Filière types: AP, APC, etc.
- Ceiling amount tracking
- Printable bordereau forms for physical submission

### Currency

- All amounts in Tunisian Dinars (DT/TND)
- Pricing examples: Starter plan 40-60 DT/month

### Language

- UI entirely in French
- Date format: DD/MM/YYYY
- Number format: Comma as decimal separator

---

## MVP Scope (Phase 1)

The Minimum Viable Product includes:

1. **Authentication & Account Management**
   - Email/password login
   - Role management (Praticien/Secrétaire)
   - Cabinet profile configuration

2. **Interactive Calendar**
   - Day/Week/Month views
   - Drag-and-drop appointments
   - Color-coded status

3. **Patient Records**
   - Patient creation/management
   - Evaluation forms
   - Session notes

4. **Basic Billing**
   - Cash and check payments
   - Payment tracking
   - Balance management

---

## Key Performance Indicators

| KPI | Target |
|-----|--------|
| Time saved on admin tasks | Measurable reduction |
| Churn rate | < 2% per month |
| Active patient records | Growing usage metric |

---

## Project Governance

### Documentation Structure

```
ai-governance/
├── project-context.md      ← This file
├── architecture.md         ← Technical architecture
├── phases.md               ← Development phases and tasks
├── decisions.md            ← Strategic decisions and risks
├── status.md               ← Current project state
├── antigravity/
│   ├── skills.md           ← Developer AI capabilities
│   └── rules.md            ← Developer AI constraints
└── reports/
    ├── implementation-plans/
    ├── development/
    └── reviews/
```

### Workflow Protocol

All agent interactions follow `templates/prompt-catalog.md`.

No workflow step may be skipped.

---

## Reference Documents

| Document | Purpose | Location |
|----------|---------|----------|
| PRD | Original requirements | `/PRD.md` |
| CTO Skills | CTO AI capabilities | `/claude/skills.md` |
| CTO Rules | CTO AI constraints | `/claude/rules.md` |
| Templates | Document standards | `/templates/` |

---

## Important Notes

- This is a healthcare application: patient data privacy is paramount
- Tunisia-specific features (CNAM) are critical for market fit
- Mobile-responsive design is essential (practitioners use phones between sessions)
- The UI must be in French with Tunisian conventions
