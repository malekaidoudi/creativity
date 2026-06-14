# Implementation Plan - TASK-04-04: Drag-and-Drop Implementation

This document outlines the architecture, drag-and-drop API bindings, visual ghost previews, validations, and undo mechanisms for rescheduling appointments in the Calendar Week View.

## Goal Description

Provide a smooth, highly interactive scheduler interface where practitioners and secretaries can drag appointment cards in the Calendar Week View and drop them onto different time slots or days to change their date and hours. The feature includes:
1. **HTML5 Drag-and-Drop Bindings**: Native web API usage for fast, dependency-free dragging.
2. **Visual Ghost Hover Previews**: Dashed-border placeholder cards snapping to target slots dynamically to show where the card will land.
3. **Automated Server Checks**: Re-run practitioner conflict checks and cabinet opening hours validations on dropping.
4. **Action Undo Toast**: A non-intrusive notification banner showing `"Rendez-vous déplacé. [Annuler]"` allowing single-click reversion of the reschedule.

---

## User Review Required

> [!IMPORTANT]
> **Drag Capability Constraints**
> To prevent clinical history distortion and administrative errors:
> - Appointments in `PRESENT` (En séance) or `CANCELLED` (Annulé) status will **not** be draggable.
> - Only `SCHEDULED` (Planifié), `CONFIRMED` (Confirmé), and `WAITING` (En salle d'attente) appointments can be rescheduled via drag-and-drop gestures.

> [!TIP]
> **Performance & Responsiveness**
> By relying on the native HTML5 Drag and Drop API rather than external libraries (like `react-dnd` or `@dnd-kit/core`), we keep the React build lightweight with 0kb added bundle overhead, ensuring fast interaction feedback (low INP score).

---

## Open Questions

* No open questions at this time.

---

## Proposed Changes

### 1. Calendar View Updates

#### [MODIFY] [calendar-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/calendar/calendar-page.tsx)
- **State Additions**:
  - `draggedAppt`: The `Appointment` object currently being dragged, or `null`.
  - `dragOverSlot`: An object representing `{ dateStr: string; timeStr: string }` indicating the slot currently hovered over during a drag, or `null`.
  - `undoState`: An object representing `{ apptId: string; oldStartTime: string; oldEndTime: string }` representing the previous position of the last rescheduled appointment, or `null`.
  - `undoMessage`: A string display for the undo toast, or `null`.
- **Event Handlers**:
  - `handleDragStart(e, appt)`: Fired when starting to drag a card. Saves the appointment state, sets visual dragging classes (e.g. `opacity-45`), and specifies drag metadata.
  - `handleDragEnd(e)`: Fired when the drag gesture terminates. Resets dragging states.
  - `handleDragOverSlot(e, dateStr, timeStr)`: Prevents default browser behaviors to allow drop, and updates `dragOverSlot` dynamically.
  - `handleDropOnSlot(e, dateStr, timeStr)`: Executed on dropping:
    - Calculates the new start and end times based on the dragged appointment's duration.
    - Saves old coordinates to `undoState` for rollback possibilities.
    - Executes `appointmentService.updateAppointment` to request changes.
    - If successful, triggers `fetchAppointments()`, sets `undoMessage`, and fires an auto-clear timeout for the banner after 8 seconds.
    - If rejected by the backend (e.g. practitioner conflict, closed operating hours), displays the server validation error inside the calendar header alerts while keeping the card in its original place.
  - `handleUndoReschedule()`: Executes a revert PATCH call restoring previous start/end times, then clears `undoState` and `undoMessage`.
- **Render UI Adjustments**:
  - **Draggable Cards**: Make card components `draggable={appt.status !== 'PRESENT' && appt.status !== 'CANCELLED'}` and bind drag start/end hooks. Add a dashed style outline if the card is actively being dragged.
  - **Dynamic Ghost Preview**: In each Day Column timeline, render a dashed-bordered ghost preview showing the patient's name and type matching the dragged card's duration at the coordinates of `dragOverSlot` if `dragOverSlot.dateStr` matches the column date.
  - **Undo Toast Component**: Append a floating toast overlay at the bottom of the viewport showing the success message and a clickable `"Annuler"` button.

---

## Verification Plan

### Automated Checks
Ensure frontend builds and type-checks successfully:
```bash
npx pnpm --filter @cabinet-kines/web run build
npx pnpm --filter @cabinet-kines/web run lint
```

### Manual Verification
1. **Initiate Drag**: Click and hold a blue/green card in the week grid, verifying it becomes semi-transparent and moves with the cursor.
2. **Ghost Previews**: Hover the dragged element over another day or hour, confirming a placeholder box snaps to the grid.
3. **Reschedule Slot Change**: Drop the card onto a new time slot, checking that it shifts to the target slot and triggers a successful API write.
4. **Validation Check**: Drop a card onto a closed slot or a slot where the practitioner has a conflict, verifying that the card returns to its original position and a clean error message is displayed.
5. **Undo Action**: Click the "Annuler" button on the notification pop-up, checking that the card moves back to its previous position and the DB changes are reversed.
6. **Cancel Gesture**: Press `Escape` while dragging or drop outside the calendar boundaries, confirming the card returns to its original position without triggering network requests.
