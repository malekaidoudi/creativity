# Implementation Plan - TASK-06-04: French Localization

This document outlines the approach to audit, standardize, and localize all user-facing elements in French (TASK-06-04). This includes unifying date/time formatting, Dinars currency formatting, pluralization helpers, and French accessibility labels.

## Goal Description

To achieve a highly premium and polished user experience, the interface must present consistent, natural, and grammatically correct French. Currently, formatting logic (like date formatting `toLocaleDateString` and currency suffixes `.toFixed(3) + " DT"`) is duplicated inline, plural words are represented with static parentheses (like `patient(s)`), and accessibility descriptions are missing or inconsistently localized.

We will:
1. **Centralize Formatting Utilities**: Create a unified formatting helper library (`formatters.ts`) for currency (TND), date (`dd/MM/yyyy`), time (`HH:mm`), and pluralization rules.
2. **Audit User-Facing Text**: Ensure natural, professional French across all forms, buttons, placeholder text, and page content.
3. **Pluralization Unification**: Replace visual shortcuts (e.g. `membre(s)`) with correct pluralization rules.
4. **Accessibility (A11y) Polish**: Unify all standard `aria-label`, `alt`, and `title` tags into accurate French translations.

---

## User Review Required

> [!NOTE]
> **Tunisian Dinar Currency Symbol Formatter**
> The Tunisian Dinar (TND) has 3 decimal places (millimes). We will format it using the standard `fr-TN` locale. In standard French representation, this appears as `12,345 TND` or `12,345 DT`. We propose using the Dinar Tunisien representation (`12,345 DT` or `12,345 TND`) consistently across dashboard cards, lists, and form inputs.

---

## Open Questions

> [!IMPORTANT]
> **Should we display Dinars as "TND" or "DT" in raw text labels?**
> - *Proposal*: Use `TND` for official billing registers, and keep `DT` for lightweight badges/inputs since local physiotherapist cabinets are accustomed to the `DT` symbol. We will support both or default to `TND` using a configuration parameter in `formatCurrency`.

---

## Proposed Changes

### Core Formatting Library

#### [NEW] [formatters.ts](file:///Volumes/Data/Works/creatvité/apps/web/src/lib/formatters.ts)
- Create helper functions using React-safe `Intl` APIs:
  - `formatCurrency(amount: number | string | null | undefined, suffix?: 'TND' | 'DT'): string`: formats Dinars to 3 decimal places.
  - `formatDate(date: Date | string | null | undefined): string`: outputs `dd/MM/yyyy`.
  - `formatTime(date: Date | string | null | undefined): string`: outputs `HH:mm`.
  - `formatDateTime(date: Date | string | null | undefined): string`: outputs `dd/MM/yyyy HH:mm`.
  - `pluralize(count: number, singular: string, plural: string): string`: French plural rules (plural starting from 2; e.g. `0 patient`, `1 patient`, `2 patients`).

---

### UI Component & Page Integrations

Unify copy, formatters, and add missing accessibility attributes (`aria-label`, descriptions).

#### [MODIFY] [patients-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/patients/patients-page.tsx)
- Replace inline date formatting with `formatDate`.
- Unify patient counts to use the `pluralize` helper: `"Total : " + pluralize(totalCount, "patient", "patients")`.
- Audit all input fields (add dynamic validation message check) and button elements for French labels.

#### [MODIFY] [patient-detail-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/patients/patient-detail-page.tsx)
- Replace all currency `toFixed(3)` calculations with `formatCurrency`.
- Replace inline date formatting with `formatDate`/`formatDateTime`.
- Audit clinical, administrative, and appointment tabs for consistent French copywriting.

#### [MODIFY] [billing-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/billing/billing-page.tsx)
- Replace total revenue summaries with `formatCurrency`.
- Inject `formatDate` and standard filter labels.
- Add `aria-label` tags to edit/delete buttons inside tables.

#### [MODIFY] [financial-dashboard.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/billing/financial-dashboard.tsx)
- Unify revenue trend tooltips, donut labels, and comparison bar charts to use `formatCurrency`.
- Ensure all relative time ranges (presets) display appropriate French labels.

#### [MODIFY] [calendar-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/calendar/calendar-page.tsx)
- Ensure French translation of day headers, calendar grids, and duration slots.
- Format all calendar popover dates/times to follow `dd/MM/yyyy` and `HH:mm`.

#### [MODIFY] [appointment-detail-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/appointments/appointment-detail-page.tsx)
- Use standard `formatDate` and `formatTime` for scheduled appointment slots.
- Format service pricing using `formatCurrency`.

#### [MODIFY] [cabinet-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/settings/cabinet-page.tsx)
- Audit service item durations, configuration instructions, and pricing forms to use standardized formatting.

#### [MODIFY] [users-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/settings/users-page.tsx)
- Audit roles and active counts: use pluralization helper for member counts.

#### [MODIFY] [app-layout.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/layout/app-layout.tsx)
- Audit menu items, user dropdown options, and breadcrumb lists.

#### [MODIFY] [appointment-modal.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/calendar/appointment-modal.tsx)
- Use central formatting utilities for service items.

#### [MODIFY] [payment-modal.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/billing/payment-modal.tsx)
- Use formatters for dinars inputs and transaction date fields.

---

## Verification Plan

### Automated Tests
Ensure types compile and linter passes:
```bash
npx pnpm --filter @cabinet-kines/web run lint
npx pnpm --filter @cabinet-kines/web run build
```

### Manual Verification
1. **Currency Check**: Verify all currency representations load with exactly 3 decimals (e.g. `12,500 TND` or `12,500 DT`) and follow standard spacing rules.
2. **Date Check**: Confirm list dates render exactly as `dd/MM/yyyy` (e.g. `14/06/2026`) and hours as `HH:mm` (e.g. `15:08`).
3. **Pluralization Check**: Filter patient lists or users to verify that counts display correctly:
   - `0 patient` or `1 patient`
   - `2 patients` or `5 patients`
4. **Accessibility Check**: Use browser inspector to check that icon buttons (like edit/delete icons or dropdown toggles) contain descriptive French `aria-label` tags.
