# IMPLEMENTATION PLAN

TASK ID: TASK-02-04

PHASE: PHASE-02 (Authentication & User Management)

CREATED BY: Developer AI

DATE: 2026-06-14

---

## Task Understanding

This plan outlines the implementation of the authentication user interfaces and global state management inside the React frontend application (`apps/web`).

The frontend client needs to authenticate users, manage token state, dynamically intercept requests to handle token expiration/renewal via HttpOnly refresh cookies, and secure medical/cabinet settings pages based on user roles (`PRATICIEN` vs `SECRETAIRE`).

Specifically, we will implement:
1. An API client using Axios configured with interceptors for attaching access tokens and handling silent refresh flows on `401 Unauthorized` responses.
2. A typed `AuthService` handling authentication requests.
3. An `AuthContext` and provider mapping states for the current authenticated user, tokens, loading indicators, and login/register/logout handlers.
4. A `ProtectedRoute` router wrapper component defending pages from unauthenticated requests and restricting view bounds according to role permissions.
5. Base shadcn/ui components (`Button`, `Input`, `Label`, `Card`) stubbed with Tailwind for premium styling layouts.
6. A form-validated Login page.
7. A form-validated Cabinet + Practitioner registration page.
8. Wire Routing mappings in `App.tsx` and wrap the entry module inside `AuthProvider`.

---

## Affected Components

Frontend:
- `apps/web/src/types/auth.ts` - Declares user/payload interfaces.
- `apps/web/src/services/api.ts` - Creates and intercept-binds Axios.
- `apps/web/src/services/auth.service.ts` - Calls backend HTTP routes.
- `apps/web/src/providers/auth-provider.tsx` - Holds global React state.
- `apps/web/src/components/auth/protected-route.tsx` - Route guards.
- `apps/web/src/components/ui/` - Stubs for base Tailwind styles.
- `apps/web/src/pages/auth/login-page.tsx` - Login UI.
- `apps/web/src/pages/auth/register-page.tsx` - Register UI.
- `apps/web/src/App.tsx` - Router structure.
- `apps/web/src/main.tsx` - Wrappers setup.

Backend / Database:
- None.

---

## Files To Create

- `apps/web/src/types/auth.ts`
- `apps/web/src/services/api.ts`
- `apps/web/src/services/auth.service.ts`
- `apps/web/src/providers/auth-provider.tsx`
- `apps/web/src/components/auth/protected-route.tsx`
- `apps/web/src/components/ui/button.tsx`
- `apps/web/src/components/ui/input.tsx`
- `apps/web/src/components/ui/label.tsx`
- `apps/web/src/components/ui/card.tsx`
- `apps/web/src/pages/auth/login-page.tsx`
- `apps/web/src/pages/auth/register-page.tsx`

---

## Files To Modify

- `apps/web/src/App.tsx`
- `apps/web/src/main.tsx`

---

## Technical Approach

1. **Axios client with interceptors**:
   - Establish Axios client at `src/services/api.ts` with credentials support.
   - On request: inject bearer token if present in memory.
   - On response error: if status is 401, check if we've already retried. If not, request `POST /auth/refresh`, update memory token, and replay the original request. If refresh fails, call logout to clear active credentials.

2. **Auth Provider (`src/providers/auth-provider.tsx`)**:
   - Maintains `user`, `accessToken`, and `isLoading`.
   - On mount: trigger a silent token refresh (`authService.refresh()`) to retrieve current user status without prompting for credentials.
   - Exposes asynchronous helpers: `login()`, `register()`, `logout()`.

3. **Protected Route (`src/components/auth/protected-route.tsx`)**:
   - Wraps private paths. Displays a full-screen loading spinner while `isLoading` is true.
   - Redirects to `/login` if unauthenticated.
   - Asserts `allowedRoles` matches user.role to prevent unauthorized operations.

4. **shadcn/ui stubs**:
   - Create lightweight, custom-styled reusable primitives under `src/components/ui/` using `clsx` and `tailwind-merge` class managers to match premium CSS configurations.

5. **Validated Login and Registration Pages**:
   - Use `react-hook-form` with `zodResolver` to handle validation messages and state transitions.
   - Craft high-end aesthetics (glassmorphic cards, Outfit/Inter typography, harmonious primary colors, subtle hover transitions, and dark/light compatibility).

---

## Data Model Changes

- None.

---

## API Changes

- None.

---

## UI/UX Changes

- Exposes interactive and beautifully validated Login and Registration views.
- Restricts calendar, settings, billing, and patient views behind authentication wrappers.
- Implements micro-animations (e.g. spinning loaders, hover scale transforms).

---

## Security Considerations

- **XSS Prevention**: Access tokens are kept in-memory; refresh tokens are stored in HttpOnly cookies, shielding them from DOM script access.
- **CSRF Protection**: Refresh endpoint calls use custom headers and strict CORS verification filters configured on the backend.
- **Form Sanitization**: Zod validation filters out malformed strings and rejects SQL/HTML injection attempts.

---

## Testing Strategy

Automated compilation and lint checks:
- Build check: `npx pnpm --filter @cabinet-kines/web run build`
- Linter validation: `npx pnpm --filter @cabinet-kines/web run lint`

Manual validation:
- Test auto-login via active cookie.
- Test form validation boundaries (invalid email formats, short passwords).
- Verify access blockages when trying to load `/settings` manually.
- Confirm request replays via mock 401 triggers.

---

## Risks

- **Infinite Refresh Loops**: If `POST /auth/refresh` itself returns 401 and the interceptor triggers another refresh, it could lock the browser.
  *Mitigation*: Guard refresh interceptor logic to never intercept/retry requests heading to the auth module path (`/auth/refresh` or `/auth/login`).

---

## Questions For CTO

- Do you prefer storing context states (like user credentials) in React Context directly, or should we set up a lightweight state manager like Zustand?
  *(Recommendation: Context API is perfectly suited for base auth variables and avoids adding another module bundle to the project).*

---

STATUS: WAITING_FOR_CTO_APPROVAL
