# IMPLEMENTATION PLAN

TASK ID: TASK-02-05

PHASE: PHASE-02 (Authentication & User Management)

CREATED BY: Developer AI

DATE: 2026-06-14

---

## Task Understanding

The goal of this task is to implement the User Management interface under the Settings panel inside the frontend application (`apps/web`). This page will allow practitioners of a cabinet to list staff members, register new practitioner or secretary users, update user profiles, and deactivate accounts (soft delete).

Strict access constraints apply:
1. Only users with the `PRATICIEN` role can access this page. Secretaries must be blocked from viewing or managing staff.
2. Practitioners are protected from self-deactivation: the interface will block practitioners from attempting to deactivate their own active session.
3. Forms must be validated on the client side using Zod schemas before being sent to the backend.

---

## Affected Components

Frontend:
- `apps/web/src/services/user.service.ts` - Calls backend `/cabinet/users` endpoints.
- `apps/web/src/components/ui/dialog.tsx` - Reusable modal overlay component.
- `apps/web/src/components/ui/select.tsx` - Reusable dropdown selector.
- `apps/web/src/components/ui/badge.tsx` - Badge components for roles and states.
- `apps/web/src/components/settings/user-form-modal.tsx` - Form overlay for adding/editing users.
- `apps/web/src/components/settings/deactivate-confirm-modal.tsx` - Confirmation prompt for deactivation.
- `apps/web/src/pages/settings/users-page.tsx` - Main page rendering users table.
- `apps/web/src/App.tsx` - Wires settings paths and navigation triggers.

Backend / Database:
- None.

---

## Files To Create

- `apps/web/src/services/user.service.ts`
- `apps/web/src/components/ui/dialog.tsx`
- `apps/web/src/components/ui/select.tsx`
- `apps/web/src/components/ui/badge.tsx`
- `apps/web/src/components/settings/user-form-modal.tsx`
- `apps/web/src/components/settings/deactivate-confirm-modal.tsx`
- `apps/web/src/pages/settings/users-page.tsx`

---

## Files To Modify

- `apps/web/src/App.tsx`

---

## Technical Approach

1. **User Management Service (`src/services/user.service.ts`)**:
   - Wraps standard CRUD APIs:
     - `getUsers()`: Calls `GET /v1/cabinet/users`.
     - `createUser(dto)`: Calls `POST /v1/v1/cabinet/users`.
     - `updateUser(id, dto)`: Calls `PATCH /v1/cabinet/users/:id`.
     - `deactivateUser(id)`: Calls `DELETE /v1/cabinet/users/:id`.

2. **Dialog & Select Primitives (`src/components/ui/`)**:
   - Create a clean modal container `Dialog` using React portals or basic absolute overlays with backdrop-filters (`backdrop-blur`) and zoom-animations.
   - Create a styled select container wrapper mapping standard selection values with Outfit aesthetics.

3. **User Modals (`src/components/settings/`)**:
   - **`UserFormModal`**: Handles both creation and updates. Binds React Hook Form with Zod schemas. On updates, password input is hidden.
   - **`DeactivateConfirmModal`**: Simple confirmation card explaining the impact of account deactivation.

4. **Staff Management View (`src/pages/settings/users-page.tsx`)**:
   - Checks `user?.role === 'PRATICIEN'` via Context. Renders a `403 Forbidden` error screen if unauthorized.
   - Renders a clean list table showing Name, Email, Role badge (`PRATICIEN` in emerald/indigo, `SECRETAIRE` in blue), and Active Status (active in green, inactive in red).
   - Implements Action buttons for editing and deactivating users. Disables deactivation for the current logged-in user.

5. **Routing (`src/App.tsx`)**:
   - Map route `/settings/users` to `UsersPage` wrapped inside `<ProtectedRoute allowedRoles={['PRATICIEN']}>`.
   - Update Header navigation to display a "Membres du Cabinet" config button for logged-in practitioners.

---

## Data Model Changes

- None.

---

## API Changes

- None.

---

## UI/UX Changes

- Exposes a new Staff Settings page (`/settings/users`) for practitioners.
- Integrates interactive validation and confirmation dialogues.
- Displays responsive status badges.

---

## Security Considerations

- **Client-Side Authorization**: Enforces role access checks (`allowedRoles={['PRATICIEN']}`) at the router level.
- **Safeguard Enforcement**: Disables deactivation buttons for the practitioner's own account.
- **Form Sanitization**: Zod validation filters out malformed strings and rejects SQL/HTML injection attempts.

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
1. **Access Prevention**: Log in as a Secretary. Attempt to load `/settings/users`. Verify redirection/unauthorized prompt.
2. **User Creation**: Log in as a Practitioner. Create a new Secretary. Verify that the table updates.
3. **User Update**: Edit the newly created Secretary's name. Verify changes.
4. **Self-Deactivation check**: Try to deactivate the logged-in Practitioner account. Verify that the button is disabled.
5. **Deactivation**: Deactivate the Secretary user. Verify status changes to inactive.

---

## Risks

- **Form Mismatches**: Edit payloads require only subset fields (no passwords).
  *Mitigation*: Separate form schemas dynamically based on the modal state (`mode: 'create' | 'edit'`).

---

## Questions For CTO

- None.

---

STATUS: WAITING_FOR_CTO_APPROVAL
