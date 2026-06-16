# IMPLEMENTATION PLAN

TASK ID: TASK-02-06

PHASE: PHASE-02 (Authentication & User Management)

CREATED BY: Developer AI

DATE: 2026-06-14

---

## Task Understanding

The goal of this task is to implement the Cabinet Settings interface inside the Settings panel of the frontend application (`apps/web`). This page allows users to view and manage practice details, including name, address, contact numbers, logo URLs, weekly opening hours, and session types/pricing rules.

This frontend module will integrate with the backend `GET /cabinet` and `PATCH /cabinet` endpoints.
Strict access constraints apply:
1. **Access Matrix**: Both roles (`PRATICIEN` and `SECRETAIRE`) can access the page.
2. **Read-Only Mode**: Secrétaires have read-only access. The UI will disable input controls and hide update buttons when logged in as a secretary, preventing attempts to modify cabinet parameters.
3. **Form Validations**: Practitioners can update settings. Forms will validate inputs using Zod schemas matching backend constraints (e.g. session durations between 5 and 240 minutes, positive prices).

---

## Affected Components

Frontend:
- `apps/web/src/types/cabinet.ts` - Declares Cabinet data structures.
- `apps/web/src/services/cabinet.service.ts` - Wraps API requests.
- `apps/web/src/pages/settings/cabinet-page.tsx` - Settings layout and form logic.
- `apps/web/src/App.tsx` - Wires routes and navigation options.

Backend / Database:
- None (uses existing TASK-02-03 backend).

---

## Files To Create

- `apps/web/src/types/cabinet.ts`
- `apps/web/src/services/cabinet.service.ts`
- `apps/web/src/pages/settings/cabinet-page.tsx`

---

## Files To Modify

- `apps/web/src/App.tsx`

---

## Technical Approach

1. **Cabinet Service (`src/services/cabinet.service.ts`)**:
   - `getCabinet()`: Calls `GET /v1/cabinet` returning active configurations.
   - `updateCabinet(dto)`: Calls `PATCH /v1/cabinet` saving settings updates.

2. **Cabinet Types (`src/types/cabinet.ts`)**:
   - Defines standard interfaces:
     - `SessionType`: `{ name: string; duration: number; price: number }`
     - `Cabinet`: `{ id: string; name: string; address?: string; logoUrl?: string; phone?: string; email?: string; openingHours?: Record<string, string>; sessionTypes?: SessionType[] }`

3. **Form & Validation Layout (`src/pages/settings/cabinet-page.tsx`)**:
   - Uses `react-hook-form` and Zod to manage and validate values:
     - Clinic fields: name (required, min 2 chars), address, email (optional, email format validation), phone, logoUrl.
     - Opening Hours: structured fields for weekdays (Monday to Sunday) allowing custom start and end times (e.g. "08:00 - 18:00" format).
     - Session Types: dynamic array form fields allowing practitioner to append new types, delete custom items, and configure:
       - `name`: string, min 2 characters.
       - `duration`: integer, 5 to 240 minutes.
       - `price`: number, positive.
   - Restricts operations dynamically:
     - Sets fields as `disabled` and hides the Save button if `user.role === 'SECRETAIRE'`.
     - Displays error alerts, loading states, and success indicators on edits.

4. **Routing & Headers Setup**:
   - Registers path `/settings/cabinet` in `App.tsx` wrapped in `<ProtectedRoute>`.
   - Modifies `DashboardHome` configuration card to render a "Configuration du Cabinet" link.

---

## Data Model Changes

- None.

---

## API Changes

- None.

---

## UI/UX Changes

- Exposes a new Cabinet Settings page (`/settings/cabinet`) accessible to all authenticated cabinet employees.
- Visual dynamic forms matching Outfit typography, with input feedback and responsive cards.
- Read-only indicator banner displayed for secretaries.

---

## Security Considerations

- **Authorization Checking**: Inputs are disabled on the client side for secretaries. Note that the backend `PATCH /cabinet` endpoint will also block updates via the `@Roles(Role.PRATICIEN)` decorator.
- **Form Sanitization**: Zod validation filters out malformed strings.

---

## Testing Strategy

Automated checks:
- Verify build compiling results:
  ```bash
  npx pnpm --filter @cabinet-kines/web run build
  ```
- Verify static linter results:
  ```bash
  npx pnpm --filter @cabinet-kines/web run lint
  ```

Manual validation:
1. **Cabinet Retrieval**: Log in as a Secretary or Practitioner. Verify that current settings load.
2. **Role Restrictions**: Log in as a Secretary. Verify that inputs are read-only and no Save buttons appear.
3. **Validations**: Log in as a Practitioner. Update cabinet settings with negative session prices or invalid emails; verify Zod error warnings.
4. **Successful updates**: Update settings with valid data. Click save and verify success alerts. Check reload returns new details.
