# Implementation Plan - TASK-06-01: Application Layout

This document outlines the architecture, layout, sidebar navigation, and integration flow for implementing the Unified Application Layout (TASK-06-01).

## Goal Description

The objective of this task is to implement a unified, responsive application layout shell (`AppLayout`) for the CabinetKinés SaaS. Currently, every page manages its own top header, theme toggle, and logout routing, causing visual inconsistency and layout duplication. 

We will introduce a central parent layout route wrapping all protected screens to provide:
1. **Responsive Collapsible Sidebar**: Left-hand navigation list displaying active routes, matching brand tags, and role-based items. Shrinks into a mobile hamburger slide-out menu on small devices.
2. **Global Page Header**: Sticky top header rendering:
   - Mobile navigation menu toggler.
   - Dynamic Breadcrumbs: automatically maps paths (e.g. `/patients/:id` to `Accueil / Patients / Dossier Patient`).
   - Profile Dropdown: displays name, role badge, theme switcher, and logout functionality.
3. **Outlet Wrapper**: Main scrollable grid wrapping the React Router `<Outlet />` parent channel.

---

## User Review Required

> [!IMPORTANT]
> **React Router Outlet Parent Route**
> Instead of rendering standalone wrappers inside page views, we will wire `AppLayout` as a parent route inside `App.tsx` (using `<Outlet />`). We will remove the duplicated header blocks across all individual pages (`App.tsx`'s `DashboardHome`, `patients-page.tsx`, `patient-detail-page.tsx`, `calendar-page.tsx`, `appointment-detail-page.tsx`, and `billing-page.tsx`) to unify layout flows under a single source of truth.

---

## Open Questions

* No open questions at this time.

---

## Proposed Changes

### Layout Components

#### [NEW] [app-layout.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/layout/app-layout.tsx)
- Unified layout shell:
  - Sidebar: links for Home (`/`), Calendar (`/calendar`), Patients (`/patients`), and Billing (`/billing`). Renders `settings` child links if the logged-in user is a `PRATICIEN`.
  - Highlight current active nav item using `<NavLink>` active styles.
  - Responsive layout drawer toggles for small screens.
  - Profile Dropdown menu displaying:
    - User details (First/Last name, role tag).
    - Light/Dark mode theme switch toggle.
    - Log out action button.
  - Breadcrumbs parser: Maps `location.pathname` split segments to user-friendly titles (e.g. `Facturation & Règlements`, `Agenda`).

---

### Integration Routing

#### [MODIFY] [App.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/App.tsx)
- Import `AppLayout` and wrap guarded routes in a single parent path.
- Clean up `DashboardHome` component to remove its duplicate header block, making it a pure dashboard metrics view.

#### [MODIFY] [billing-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/billing/billing-page.tsx)
- Remove duplicate inline `<header>` HTML block from the page layout structure.

#### [MODIFY] [patients-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/patients/patients-page.tsx)
- Remove duplicate inline `<header>` HTML block from the page layout structure.

#### [MODIFY] [patient-detail-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/patients/patient-detail-page.tsx)
- Remove duplicate inline `<header>` HTML block from the page layout structure.

#### [MODIFY] [calendar-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/calendar/calendar-page.tsx)
- Remove duplicate inline `<header>` HTML block from the page layout structure.

#### [MODIFY] [appointment-detail-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/appointments/appointment-detail-page.tsx)
- Remove duplicate inline `<header>` HTML block from the page layout structure.

---

## Verification Plan

### Automated Checks
Run standard compilation tests to verify clean typescript assets and code cleanliness:
```bash
npx pnpm --filter @cabinet-kines/web run lint
npx pnpm --filter @cabinet-kines/web run build
```

### Manual Verification
1. **Dynamic Navigation**: Navigate between Agenda, Patients, and Billing, confirming active route highlights and smooth path transitions.
2. **Breadcrumbs**: Confirm path maps to breadcrumb text (e.g. on `/patients/123-abc`, displays `Accueil / Patients / Dossier Patient`).
3. **Mobile Drawer**: Check mobile drawer hamburger buttons toggle properly on viewport scaling.
4. **Theme Switcher**: Verify profile menu theme toggle updates HTML class names instantly.
