# Implementation Plan - TASK-03-03: Patient List Frontend

## Goal Description
The objective of this task is to implement the Patient List interface for the CabinetKinés React application. This dashboard will allow clinic practitioners and secretaries to list, search, filter, and paginate patients, open detailed records, and register new patients via a Zod-validated modal form.

The frontend component will support:
1. **Interactive Listing**: A list of patients displaying key parameters (names, age/birthdate, phone, and CNAM badges).
2. **Fuzzy Search & Filters**: Search field query matching names or phones, and a CNAM coverage toggle filter.
3. **Pagination Layout**: Numeric pagination buttons with a page-size selector (10, 25, 50).
4. **Role-Based Visibility**:
   - `SECRETAIRE` users see only administrative fields. The patient creation form will completely hide medical fields (`anamnesis` and `initialEvaluation`).
   - `PRATICIEN` users see all fields, including medical anamnesis and initial evaluations.
5. **Add Patient Modal Dialog**: Form modal protected with Zod constraints validating name lengths, optional emails, and positive CNAM ceilings.
6. **Dashboard & Sidebar Integration**: Clicking on the dashboard "Dossiers Patients" card or top menu links will route users to the patient listings panel.

---

## User Review Required

> [!IMPORTANT]
> **CNAM Form Section**: CNAM fields (CNAM number, filiere, and ceiling) are optional. We will implement a toggle switch or checkbox ("Assuré CNAM") within the Add Patient form. Toggling this switch will dynamically slide open/reveal these CNAM-specific fields.

> [!WARNING]
> **Client-Side Medical Data Masking**: Although the backend strictly sanitizes patient models for secretary roles, we will also enforce this limit in the UI. If the logged-in user is a secretary (`user.role === 'SECRETAIRE'`), the medical text areas in the patient forms will be completely hidden from the DOM to avoid UI confusion or attempts to submit unauthorized payloads.

---

## Open Questions

> [!NOTE]
> **Q: Should patient deletion be accessible directly from the list page?**
> *Recommendation*: To prevent accidental deletion of patient histories, the delete action will only be present on the detailed patient page (`/patients/:id`) for practitioners, and completely omitted from the patient list cards/rows.

---

## Proposed Changes

### Patient Types

#### [NEW] [patient.ts](file:///Volumes/Data/Works/creatvité/apps/web/src/types/patient.ts)
- Defines typescript structures for:
  - `Patient` (matching backend database properties)
  - `PaginatedPatientsResponse` (encapsulating pagination counts, limit, page, and patient items)

---

### Patient Services

#### [NEW] [patient.service.ts](file:///Volumes/Data/Works/creatvité/apps/web/src/services/patient.service.ts)
- API client wrapper implementing queries:
  - `getPatients(params)` - Fetch list (with queries for page, limit, search, isCnam)
  - `getPatient(id)` - Fetch single patient details
  - `createPatient(payload)` - POST patient record
  - `updatePatient(id, payload)` - PATCH updates to a record
  - `deletePatient(id)` - DELETE patient record

---

### Patient Pages & Components

#### [NEW] [patients-page.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/pages/patients/patients-page.tsx)
- Unified patient listing page rendering:
  - Top search bar and CNAM filter checkbox.
  - Skeletons and empty states.
  - List of patient rows/cards linking to `/patients/:id`.
  - Pagination navigation buttons and items limit dropdown.
  - "Ajouter un patient" button triggering the create patient modal.
  - **Zod Schema Form Modal**: Renders conditional blocks (hiding anamnesis and initial evaluation for secretaries). Handles submit actions, displays error/success feedback, and resets forms.

---

### Application Entry Modules

#### [MODIFY] [App.tsx](file:///Volumes/Data/Works/creatvité/apps/web/src/App.tsx)
- Imports `PatientsPage`.
- Registers route `/patients` guarded via `<ProtectedRoute>`.
- Wraps the "Dossiers Patients" card in the Dashboard home with an interactive `<Link>` navigating to `/patients`.

---

## Verification Plan

### Automated Tests
- Run compiler validation to verify 0 build issues:
  ```bash
  npx pnpm --filter @cabinet-kines/web run build
  ```
- Run ESLint to verify 0 code quality errors:
  ```bash
  npx pnpm --filter @cabinet-kines/web run lint
  ```

### Manual Verification
- Deploy and check local dev server at [http://localhost:5173](http://localhost:5173).
- Log in as a Practitioner (`anis@kine.tn`), navigate to `/patients`, open the creation modal, verify clinical fields are visible, and create a patient.
- Log in as a Secretary (`cyrine@kine.tn`), verify clinical fields are completely hidden from the create patient modal, and register a patient.
- Verify search query typing and pagination limits updates list cards correctly.
