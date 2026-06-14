# Implementation Plan - TASK-05-02: Payment Management Frontend

This document outlines the architecture, layout, components, and service integrations for implementing the Payment Management Frontend (TASK-05-02).

## Goal Description

The objective of this task is to implement the Payment Management Frontend for the CabinetKinés SaaS. This includes:
1. **Frontend Service & Types**: Define `Payment` types and create `payment.service.ts` to call backend CRUD APIs.
2. **Dedicated Billing Page (`/billing`)**: Render a complete table history of payments with multi-faceted filters (patient lookup, payment method, date range) and summary cards.
3. **Payment Form Modal (`PaymentModal`)**: Support creation and editing of payments with:
   - Patient search autocomplete.
   - Dynamic appointment mapping: once an appointment is linked, the payment amount is auto-populated based on the session type rate configured in cabinet settings.
   - Tunisian specificity fields (CNAM billing references, Cash/Cheque checks).
4. **Patient Detail Page Integration**: Implement a "Facturation" tab inside `/patients/:id` displaying patient payments list, total billed, total paid, and remaining balance (reliquat) calculation statistics.
5. **App Layout Wires**: Add route mapping and link the dashboard "Facturation" card.

---

## User Review Required

> [!IMPORTANT]
> **Dynamic Balance & Reliquat Logic**
> The patient's remaining balance (reliquat) will be calculated in real-time by subtracting the sum of recorded payments from the total cost of all completed/confirmed sessions. Completed/confirmed sessions are filtered from the patient's appointments list (`status === 'PRESENT' || status === 'CONFIRMED'`) and mapped to the active pricing catalog stored in the cabinet configurations.

> [!NOTE]
> **Role-Based Security Masking**
> - Receptionists (`SECRETAIRE`) are authorized to create, update, view, and query all billing parameters.
> - While clinical diagnostics remain restricted on the patient details page, secretaries will be presented with the "Facturation & Règlements" tab as their default view, ensuring they can record cash collections at reception without viewing medical history.

---

## Open Questions

* No open questions at this time.

---

## Proposed Changes

### Core Types & Service

#### [NEW] [payment.ts](file:///Volumes/Data/Works/creatvité/apps/web/src/types/payment.ts)
- Type definitions: `PaymentMethod` ('ESPECES' | 'CHEQUE' | 'CNAM'), `Payment` interface, and payload interfaces (`CreatePaymentPayload`, `UpdatePaymentPayload`).

#### [NEW] [payment.service.ts](file:///Volumes/Data/Works/creatvité/apps/web/src/services/payment.service.ts)
- Exposes REST wrappers: `getPayments`, `getPayment`, `createPayment`, `updatePayment`, and `deletePayment`.

---

### Billing Modal & Pages

#### [NEW] [payment-modal.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/billing/payment-modal.tsx)
- Reusable modal dialog with Zod validation.
- Fields:
  - Patient Autocomplete search (enabled only on creation).
  - Appointment selector: queries patient's appointments on selection. If linked, reads the appointment's `sessionType` and matches it against cabinet configurations to auto-populate the amount.
  - Amount input (DT).
  - Payment Method select (ESPECES, CHEQUE, CNAM).
  - CNAM fields (renders toggles for "Prise en charge CNAM" and `cnamReference` input if CNAM is selected).
  - Payment Date picker and notes textarea.
  - Localized in French.

#### [NEW] [billing-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/billing/billing-page.tsx)
- Mounts at `/billing` route.
- Header controls: "+ Enregistrer un paiement" triggering `PaymentModal`.
- Filter parameters:
  - Patient autocomplete search text.
  - Payment method dropdown.
  - Date Range (`startDate` / `endDate`).
- Summary cards: Total Billed, Total Paid, CNAM Totals, and Cash/Cheque distributions.
- Payments listing grid: Displays date, amount, method, links, notes, and hover action triggers (edit and delete).

---

### Integrations

#### [MODIFY] [patient-detail-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/patients/patient-detail-page.tsx)
- Add state variables: `activeTab: 'clinical' | 'billing'`, `payments: Payment[]`, `sessionTypePriceMap: Map<string, number>`, and reliquat totals.
- On mount:
  - For practitioners, default `activeTab` to `'clinical'`.
  - For secretaries, hide clinical tab selectors and default `activeTab` to `'billing'`.
- Tab UI:
  - Render tab switch buttons at the top of the right column.
  - If `activeTab === 'billing'`:
    - Display financial summary stats: Total Billed, Total Paid, Solde Restant (Reliquat) with color-coded status warnings.
    - Display chronological payments list.
    - Add "+ Enregistrer un paiement" shortcut button to launch `PaymentModal` with `patientId` prefilled.

#### [MODIFY] [App.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/App.tsx)
- Register `/billing` route mapping to `BillingPage`.
- Update dashboard home "Card 3" from standard `div` wrapper to a `<Link to="/billing">` anchor.

---

## Verification Plan

### Automated Checks
Run standard compilation tests to verify clean typescript assets and code cleanliness:
```bash
npx pnpm --filter @cabinet-kines/web run lint
npx pnpm --filter @cabinet-kines/web run build
```

### Manual Verification
1. **Autocompletion Prefill**: Create an appointment for patient X with a specific session type (e.g. Kiné générale, 40 DT). Open `PaymentModal`, select Patient X, link the appointment, and verify the amount auto-prefills to `40`.
2. **Tab Security Scopes**: Login as `SECRETAIRE`, open patient profile, confirm that clinical evaluation tabs are masked, and the default view lists payment history correctly.
3. **Reliquat Calculation**: Complete a session (status `PRESENT`), verify that the patient's "Total Dû" increases, pay a partial amount, and verify the remaining "Reliquat" balance changes accordingly.
