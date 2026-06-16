# Implementation Plan - TASK-05-04: Quick Payment Flow

This document outlines the architecture, layout modifications, component updates, and event workflows for implementing the Quick Payment Flow (TASK-05-04).

## Goal Description

The objective of this task is to provide a streamlined, one-click payment registration experience optimized for receptionists. Instead of manually navigating to the billing ledger, selecting patients, and linking appointments, users will be able to launch pre-filled payment forms directly from key operational interfaces:
1. **Calendar Card Popover**: Add an "Enregistrer un règlement" action to the floating quick-action menu on the calendar.
2. **Appointment Detail Page**: Add an "Enregistrer un règlement" button to the operational workflow card.
3. **Prefilled Modal Operations**: Update `PaymentModal` to accept an optional `appointmentId` prop, automatically select the appointment on load, and auto-populate the corresponding session price configured in cabinet settings.
4. **Success Feedback UX**: Display a toast confirmation when the quick payment is submitted successfully.

---

## User Review Required

> [!IMPORTANT]
> **Unified Modal Reuse**
> To keep the code DRY and avoid fragmenting validation schemas (Zod validators), we will enhance the existing `PaymentModal` component rather than writing a duplicate lightweight quick-payment form. We will add a `prefilledAppointmentId` prop, query the active patient's appointments list, and trigger the existing session-rate auto-populate hooks, ensuring that the receptionist is presented with a fully pre-filled form requiring only a single click on "Enregistrer" to confirm.

---

## Open Questions

* No open questions at this time.

---

## Proposed Changes

### Billing Components

#### [MODIFY] [payment-modal.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/billing/payment-modal.tsx)
- Extend `PaymentModalProps` to accept an optional `appointmentId?: string | null` parameter.
- Add an effect block to auto-select the prefilled appointment ID once the patient's appointment list finishes loading:
  ```typescript
  useEffect(() => {
    if (prefilledAppointmentId && appointmentsList.length > 0) {
      setValue('appointmentId', prefilledAppointmentId)
    }
  }, [prefilledAppointmentId, appointmentsList, setValue])
  ```
- This triggers the existing auto-fill hook that reads session configurations and pre-fills the amount.

---

### Calendar Integration

#### [MODIFY] [card-popover.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/components/calendar/card-popover.tsx)
- Add `onRecordPayment: (appointment: Appointment) => void` to `CardPopoverProps`.
- Render a new quick-action button:
  - Label: `"Enregistrer un règlement"`
  - Icon: Lucide `CreditCard`
  - Position: Right below "Modifier les détails" and before the destructive cancellation button.
  - Action: Closes popover and triggers `onRecordPayment(appointment)`.

#### [MODIFY] [calendar-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/calendar/calendar-page.tsx)
- Add state variables: `isPaymentModalOpen` (boolean), `paymentPrefillPatientId` (string | null), and `paymentPrefillApptId` (string | null).
- Bind `onRecordPayment` to the `CardPopover` instance to capture popover clicks:
  ```typescript
  const handleRecordPaymentFromPopover = (appt: Appointment) => {
    setPaymentPrefillPatientId(appt.patientId)
    setPaymentPrefillApptId(appt.id)
    setIsPaymentModalOpen(true)
  }
  ```
- Render the `PaymentModal` at the bottom of the page, mapping `patientId={paymentPrefillPatientId}` and `appointmentId={paymentPrefillApptId}`.
- Trigger a browser toast/alert on success: `"Règlement enregistré avec succès."` and call `fetchAppointments()` to reload states.

---

### Appointment Detail Page

#### [MODIFY] [appointment-detail-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/appointments/appointment-detail-page.tsx)
- Import `PaymentModal` from `../../components/billing/payment-modal`.
- Add state variable `isPaymentModalOpen` (boolean).
- Render a new button inside the "Workflow & Operations" card:
  - Label: `"Enregistrer un règlement"`
  - Icon: Lucide `CreditCard`
  - Position: Renders conditionally (e.g. if the appointment status is not `CANCELLED` and not already paid, or simply always available for active statuses).
- Render the `PaymentModal` with `patientId={appointment.patientId}` and `appointmentId={appointment.id}`.
- Show success feedback alert on successful payment validation.

---

## Verification Plan

### Automated Checks
Run standard compilation tests to verify clean typescript assets and code cleanliness:
```bash
npx pnpm --filter @cabinet-kines/web run lint
npx pnpm --filter @cabinet-kines/web run build
```

### Manual Verification
1. **Calendar Flow**: Open `/calendar`, click an active appointment card to show the popover, click "Enregistrer un règlement", confirm the modal opens with Patient, Appointment, and correct amount pre-filled, click save, and check success confirmation.
2. **Detail Page Flow**: Open `/appointments/:id`, click "Enregistrer un règlement" in the sidebar card, check pre-fills, confirm payment, and verify that success toast displays.
