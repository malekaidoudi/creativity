# Implementation Plan - TASK-06-03: Error Handling & Loading States

This document outlines the architecture, design patterns, and file structure for implementing robust visual error boundaries, custom API retries, loading skeletons, empty states, and a global French toast notification system (TASK-06-03).

## Goal Description

The objective of this task is to enforce consistent, user-friendly, and highly premium error boundaries and visual loaders across the CabinetKinés React application. Currently, error blocks are handled locally through separate page states, creating inconsistency and missing visual indicators for network failures. 

We will introduce:
1. **Global React Error Boundary**: A fallback visual screen if a UI component crashes.
2. **API Error Handling & Retry Utilities**: Automatic request retries for idempotent operations (like `GET` queries) upon network errors, alongside centralized French error message mappers.
3. **Pulsing Loading Skeletons**: Standard structural loaders for listings, profiles, and forms.
4. **Reusable Empty States**: Descriptive feedback screens when grids return no data.
5. **Toast Notification System**: Global context provider to alert users on request lifecycles.

---

## User Review Required

> [!IMPORTANT]
> **Global Axios Request Retry Mechanism**
> We will configure the shared Axios API instance to intercept connection timeouts or `5xx` server responses and retry requests up to **3 times** with exponential backoff. Retries will be applied to idempotent requests (like `GET`) by default, while blocking mutations (like `POST`/`PATCH`/`DELETE`) to avoid duplicate operations.

---

## Open Questions

- No open questions at this time.

---

## Proposed Changes

### Common UI Components

#### [NEW] [error-boundary.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/common/error-boundary.tsx)
- Custom React class Component `ErrorBoundary`:
  - Captures rendering crashes and prevents page crashes.
  - Displays a premium glassmorphic modal with a warning icon, friendly French error message (`"Oups ! Une erreur inattendue s'est produite."`), error logs (collapsed by default), and actions to reload the page or navigate back home.

#### [NEW] [skeleton.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/common/skeleton.tsx)
- Structural skeleton components using Tailwind CSS pulsing animations (`animate-pulse`):
  - `<Skeleton className="..." />`: Base pulsing card/box wrapper.
  - `<TableSkeleton rows={5} cols={4} />`: Pulsing placeholder rows for tables.
  - `<FormSkeleton fields={4} />`: Pulsing input elements.
  - `<CardSkeleton />`: Layout cards placeholder.

#### [NEW] [empty-state.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/common/empty-state.tsx)
- Reusable empty state component:
  - Takes `icon` (Lucide-react), `title` (string), `description` (string), and action controls (`actionLabel`, `onAction`) to prompt data creation in tables/folders.

---

### Global Context Providers & Utilities

#### [NEW] [toast-provider.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/providers/toast-provider.tsx)
- Centralized context provider (`ToastProvider`) and a hook (`useToast`):
  - Manages active notifications state array.
  - Exposes helper methods: `success(msg)`, `error(msg)`, `warning(msg)`, `info(msg)`.
  - Automatically clears notifications after a configurable delay (default: 4 seconds) with fade-in and slide-out slide animations.
  - Renders visual icons corresponding to types (check-circle, warning, info).

#### [NEW] [error-handler.ts](file:///Volumes/Data/Works/creatvité/apps/web/src/lib/error-handler.ts)
- Expose centralized error handlers:
  - `getErrorMessage(error: any): string`: Maps HTTP codes or network disconnects to user-friendly French notifications:
    - Network error: `"Connexion réseau impossible. Veuillez vérifier votre connexion internet."`
    - `400`: `"Requête invalide. Veuillez vérifier les données."`
    - `401`: `"Session expirée. Veuillez vous reconnecter."`
    - `403`: `"Accès refusé. Vous n'avez pas les permissions nécessaires."`
    - `404`: `"Ressource introuvable."`
    - `409`: `"Un conflit de données est survenu."`
    - `5xx`: `"Une erreur serveur est survenue. Veuillez réessayer plus tard."`
    - Fallback: `"Une erreur inattendue est survenue."`
  - `handleApiError(error: any, toast: any): void`: Resolves error messages and prints error toast notifications instantly.

---

### Routing & Client Configurations

#### [MODIFY] [api.ts](file:///Volumes/Data/Works/creatvité/apps/web/src/services/api.ts)
- Configure response interceptor to enable automatic retries:
  - Intercept network disconnects or `5xx` server statuses.
  - Check request method; retry only `GET` queries.
  - Execute up to 3 retry attempts with exponential backoff (e.g. `attempt * 1000ms`).

#### [MODIFY] [main.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/main.tsx)
- Wrap application layout inside `<ToastProvider>` so that notifications are globally accessible.
- Wrap `<App />` inside `<ErrorBoundary>`.

---

### UI Page Migrations

#### [MODIFY] [patients-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/patients/patients-page.tsx)
- Replace local loader text and spinner flags with custom `<TableSkeleton rows={6} cols={5} />`.
- Replace inline empty data panels with `<EmptyState>` widgets.
- Clean up local `successMessage` / `formError` states, triggering central global toast notifications.

#### [MODIFY] [billing-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/billing/billing-page.tsx)
- Integrate custom `<TableSkeleton>` for ledger lists.
- Replace local success/failure states with global toast triggers.

---

## Verification Plan

### Automated Checks
Ensure type declarations and compilation checks pass cleanly:
```bash
npx pnpm --filter @cabinet-kines/web run lint
npx pnpm --filter @cabinet-kines/web run build
```

### Manual Verification
1. **Toast Verification**: Trigger a data change (e.g. create a patient) and confirm the success toast shows at the bottom-right.
2. **Network Offline Check**: Turn off local network connection, try loading patients list, verify that the request executes retries (visible in DevTools console) and triggers a network disconnect toast.
3. **Visual Skeletons**: Throttle network speeds (Slow 3G in Chrome DevTools), confirming that pulsing skeleton blocks render during page loading.
4. **Visual Crash Recovery**: Temporarily inject a rendering throw code inside a page component, confirming the screen recovers by showing the custom Error Boundary dashboard.
