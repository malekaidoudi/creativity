# PROJECT DECISIONS

## Purpose

This document records all strategic and technical decisions for CabinetKinés.

Only the CTO AI can validate decisions.

---

# Validated Decisions

## DEC-001

**DATE:** 2024-01-14  
**STATUS:** APPROVED

**CATEGORY:** Architecture

**DESCRIPTION:**  
Adopt a monorepo structure with separate frontend (React/Vite) and backend (NestJS) applications.

**RATIONALE:**  
- Clear separation of concerns
- Independent deployment possible
- Shared TypeScript types
- Simplified dependency management with pnpm workspaces
- Easier local development

**IMPACT:**  
- Repository structure follows apps/web and apps/api pattern
- Shared types can be extracted to packages/shared-types if needed
- Build and deployment pipelines need to handle both apps

---

## DEC-002

**DATE:** 2024-01-14  
**STATUS:** APPROVED

**CATEGORY:** Technology

**DESCRIPTION:**  
Use Prisma as the ORM for database operations.

**RATIONALE:**  
- Type-safe database access
- Automatic migration management
- Good PostgreSQL support
- Developer-friendly API
- Built-in client generation

**IMPACT:**  
- Database schema defined in prisma/schema.prisma
- Migrations managed via Prisma CLI
- Type-safe queries throughout backend

---

## DEC-003

**DATE:** 2024-01-14  
**STATUS:** APPROVED

**CATEGORY:** Architecture

**DESCRIPTION:**  
Implement multi-tenancy via cabinet_id in all tenant-specific tables.

**RATIONALE:**  
- Simple to implement
- Cost-effective (single database)
- Suitable for MVP scale
- Easy to understand and maintain

**IMPACT:**  
- Every query must filter by cabinet_id
- Authorization checks must verify cabinet ownership
- Can migrate to schema-per-tenant if needed later

---

## DEC-004

**DATE:** 2024-01-14  
**STATUS:** APPROVED

**CATEGORY:** Security

**DESCRIPTION:**  
Use JWT with short-lived access tokens (15min) and refresh tokens (7 days).

**RATIONALE:**  
- Stateless authentication
- Reduced risk from token theft
- Smooth user experience with auto-refresh
- Standard practice for SPAs

**IMPACT:**  
- Frontend must implement token refresh logic
- Backend must validate and refresh tokens
- Refresh token stored in HttpOnly cookie for security

---

## DEC-005

**DATE:** 2024-01-14  
**STATUS:** APPROVED

**CATEGORY:** UI/UX

**DESCRIPTION:**  
Use shadcn/ui as the component library with Tailwind CSS.

**RATIONALE:**  
- Accessible components out of the box
- Fully customizable (not a dependency)
- Modern design patterns
- Good dark mode support
- Active community

**IMPACT:**  
- Components copied into codebase (not npm dependency)
- Customization via CSS variables
- Consistent design system

---

## DEC-006

**DATE:** 2024-01-14  
**STATUS:** APPROVED

**CATEGORY:** Technology

**DESCRIPTION:**  
Use FullCalendar for the appointment calendar component.

**RATIONALE:**  
- Feature-rich calendar library
- Built-in drag-and-drop support
- Day/Week/Month views included
- React integration available
- Well documented

**IMPACT:**  
- License consideration (MIT for standard, commercial for premium)
- Integration with appointment data model
- Custom styling needed to match theme

---

## DEC-007

**DATE:** 2024-01-14  
**STATUS:** APPROVED

**CATEGORY:** Database

**DESCRIPTION:**  
Use UUID for all primary keys.

**RATIONALE:**  
- No sequential ID exposure
- Safe for distributed systems
- No collision risk
- Better for multi-tenant security

**IMPACT:**  
- Slightly larger storage footprint
- PostgreSQL native UUID support
- All relationships use UUID foreign keys

---

## DEC-008

**DATE:** 2024-01-14  
**STATUS:** APPROVED

**CATEGORY:** Business Rule

**DESCRIPTION:**  
Secrétaire role cannot access medical data (evolutions, anamnesis, detailed notes).

**RATIONALE:**  
- Privacy protection
- Professional responsibility boundaries
- Regulatory compliance
- Clear role separation

**IMPACT:**  
- API must filter responses based on role
- Frontend must hide/show sections based on role
- Authorization guards on sensitive endpoints

---

## DEC-009

**DATE:** 2024-01-14  
**STATUS:** APPROVED

**CATEGORY:** Architecture

**DESCRIPTION:**  
Use TanStack Query (React Query) for server state management.

**RATIONALE:**  
- Automatic caching
- Background refetching
- Optimistic updates
- Deduplication of requests
- Better than manual state management

**IMPACT:**  
- All API calls go through query hooks
- Consistent data fetching patterns
- Cache invalidation strategies needed

---

## DEC-010

**DATE:** 2024-01-14  
**STATUS:** APPROVED

**CATEGORY:** UI/UX

**DESCRIPTION:**  
Entire UI must be in French for Tunisia market.

**RATIONALE:**  
- Target market is francophone Tunisia
- Medical terminology in French
- User familiarity
- Single language simplifies MVP

**IMPACT:**  
- All text, labels, messages in French
- Date format DD/MM/YYYY
- Currency in DT (Dinars Tunisiens)
- No i18n infrastructure needed for MVP

---

## DEC-011

**DATE:** 2026-06-14  
**STATUS:** APPROVED

**CATEGORY:** Technology

**DESCRIPTION:**  
Use Vitest for frontend testing and Jest for backend testing.

**RATIONALE:**  
- Vitest integrates natively with Vite build system
- Faster test execution with Vite's transform pipeline
- Jest-compatible API (minimal learning curve)
- Jest is NestJS default, avoiding unnecessary reconfiguration
- Different test runners per app is standard in monorepos

**IMPACT:**  
- `@cabinet-kines/web` uses Vitest
- `@cabinet-kines/api` uses Jest
- Test commands remain unified via root package.json scripts

---

## DEC-012

**DATE:** 2026-06-14  
**STATUS:** APPROVED

**CATEGORY:** Database

**DESCRIPTION:**  
Cascade delete strategy for patient-related records: CASCADE for medical data, SET NULL for billing data.

**RATIONALE:**  
- Medical records (appointments, evolutions, documents) should be purged when a patient is deleted
- Billing records (payments) must be preserved for accounting, tax, and CNAM audit compliance
- Tunisia regulatory requirements necessitate payment record retention

**IMPACT:**  
- Patient → Appointments: ON DELETE CASCADE
- Patient → Evolutions: ON DELETE CASCADE
- Patient → Documents: ON DELETE CASCADE
- Patient → Payments: ON DELETE SET NULL (patient_id becomes null, record preserved)
- Appointment → Payment: ON DELETE SET NULL

---

# Hypotheses To Validate

## HYP-001

**DESCRIPTION:**  
Physiotherapists in Tunisia will pay 40-60 DT/month for SaaS software.

**REASON FOR ASSUMPTION:**  
PRD pricing strategy based on market research.

**VALIDATION METHOD:**  
Real user testing with friend (PRD mentions), market surveys.

**VALIDATION DEADLINE:**  
End of Phase 1 user testing

**STATUS:** PENDING

---

## HYP-002

**DESCRIPTION:**  
CNAM bordereau generation as PDF will be acceptable (vs. electronic submission).

**REASON FOR ASSUMPTION:**  
PRD mentions physical submission to CNAM is current practice.

**VALIDATION METHOD:**  
Confirm with practicing physiotherapists in Tunisia.

**VALIDATION DEADLINE:**  
Before Phase 2 CNAM implementation

**STATUS:** PENDING

---

## HYP-003

**DESCRIPTION:**  
Mobile-responsive web app is sufficient; native mobile app not needed for MVP.

**REASON FOR ASSUMPTION:**  
PRD specifies responsive web, not native apps.

**VALIDATION METHOD:**  
User feedback during testing.

**VALIDATION DEADLINE:**  
End of Phase 1

**STATUS:** PENDING

---

## HYP-004

**DESCRIPTION:**  
Single PostgreSQL database can handle initial user load (<100 cabinets).

**REASON FOR ASSUMPTION:**  
Neon serverless PostgreSQL should be sufficient for MVP scale.

**VALIDATION METHOD:**  
Load testing before production launch.

**VALIDATION DEADLINE:**  
Phase 1 final review

**STATUS:** PENDING

---

# Identified Risks

## RISK-001

**DESCRIPTION:**  
CNAM integration requirements may change or be unclear.

**PROBABILITY:** MEDIUM

**IMPACT:** HIGH

**MITIGATION STRATEGY:**  
- Delay CNAM to Phase 2
- Consult with practicing physiotherapists
- Design flexible data model for CNAM fields
- Use configuration-based filière types

**OWNER:** CTO

**STATUS:** OPEN

---

## RISK-002

**DESCRIPTION:**  
Healthcare data regulations in Tunisia may require specific compliance.

**PROBABILITY:** MEDIUM

**IMPACT:** HIGH

**MITIGATION STRATEGY:**  
- Research Tunisian healthcare data laws
- Implement encryption by default
- Add audit logging capability
- Consult legal expert before launch

**OWNER:** Product Owner

**STATUS:** OPEN

---

## RISK-003

**DESCRIPTION:**  
File upload for documents may have security vulnerabilities.

**PROBABILITY:** LOW

**IMPACT:** HIGH

**MITIGATION STRATEGY:**  
- Strict file type validation
- Virus scanning (Phase 2)
- Store in isolated cloud storage
- Limit file sizes
- Sanitize filenames

**OWNER:** CTO

**STATUS:** MONITORING

---

## RISK-004

**DESCRIPTION:**  
FullCalendar premium features may be needed, requiring license purchase.

**PROBABILITY:** MEDIUM

**IMPACT:** LOW

**MITIGATION STRATEGY:**  
- Start with MIT-licensed features only
- Evaluate if premium needed during Phase 1
- Budget for license if required
- Alternative: build custom calendar if needed

**OWNER:** CTO

**STATUS:** OPEN

---

## RISK-005

**DESCRIPTION:**  
Performance issues with large number of appointments in calendar view.

**PROBABILITY:** MEDIUM

**IMPACT:** MEDIUM

**MITIGATION STRATEGY:**  
- Implement date range queries
- Pagination for list views
- Virtual scrolling if needed
- Database indexing on appointment dates

**OWNER:** Developer AI

**STATUS:** MONITORING

---

## RISK-006

**DESCRIPTION:**  
Auto-logout feature may frustrate users during patient consultations.

**PROBABILITY:** MEDIUM

**IMPACT:** LOW

**MITIGATION STRATEGY:**  
- Configure reasonable timeout (30 min)
- Warning before logout
- Quick re-login flow
- Remember session option (with security trade-off)

**OWNER:** CTO

**STATUS:** OPEN

---

## RISK-007

**DESCRIPTION:**  
SMS integration providers (Tunisms, WinSMS) may have API limitations or reliability issues.

**PROBABILITY:** MEDIUM

**IMPACT:** MEDIUM

**MITIGATION STRATEGY:**  
- Phase 3 feature (not MVP blocker)
- Research multiple providers
- Implement fallback mechanism
- Queue-based sending for reliability

**OWNER:** CTO

**STATUS:** OPEN

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2024-01-14 | Claude CTO | Initial decisions and risks |
