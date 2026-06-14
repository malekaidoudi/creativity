# IMPLEMENTATION PLAN

TASK ID: TASK-01-04

PHASE: PHASE-01 (Foundation & Infrastructure)

CREATED BY:
Developer AI

DATE: 2026-06-14

---

## Task Understanding

The objective of this task is to implement the full relational database schema for CabinetKinés using Prisma ORM. We will replace the temporary dummy model with all seven core models, configure their relations, set up required indexes, write a comprehensive seeding script, and execute the initial migration.

Specifically, we will:
1. Remove the placeholder `Dummy` model from `schema.prisma`.
2. Define the core schema models: `Cabinet`, `User`, `Patient`, `Appointment`, `Evolution`, `Payment`, and `Document` matching column specifications in `architecture.md`.
3. Configure PostgreSQL constraints, relations (cascade delete constraints where appropriate), and mapping decorators (`@map` and `@@map`) to guarantee database tables and column names conform to snake_case naming conventions.
4. Set up database indexes on specific fields to optimize query execution on calendar loads and search filters.
5. Create a robust seed script (`prisma/seed.ts`) to populate development databases with realistic Tunisian practice management mock data.
6. Generate the migration logs (`npx prisma migrate dev`) to set up initial SQL constraints in the target PostgreSQL instance.

---

## Affected Components

Frontend:
- None.

Backend:
- The `PrismaService` will be regenerated to include the typed models queries (such as `prisma.cabinet`, `prisma.user`, etc.).

Database:
- Relational schema tables will be created in the target PostgreSQL database.
- Indices and foreign keys constraints will be set up.

---

## Files To Create

- `apps/api/prisma/seed.ts` - Seed script to populate mock database instances.
- `apps/api/prisma/migrations/` - Directory holding generated SQL migrations.

---

## Files To Modify

- `apps/api/prisma/schema.prisma` - Define all enums, relational models, and indices.
- `apps/api/package.json` - Configure the prisma seed script trigger key mapping.

---

## Technical Approach

1. **Populate schema.prisma**:
   Wrote the database entities, mapping relations, HSL structures, and index tables:
   - **Enums**: `Role` (`PRATICIEN`, `SECRETAIRE`), `AppointmentStatus` (`SCHEDULED`, `CONFIRMED`, `WAITING`, `PRESENT`, `ABSENT`, `CANCELLED`), `PaymentMethod` (`ESPECES`, `CHEQUE`, `CNAM`), `DocumentCategory` (`ORDONNANCE`, `IMAGERIE`, `AUTRE`).
   - **Model Mapping**: Use UUID keys (`@db.Uuid` and `@default(uuid())`) and ensure `@map`/`@@map` directives map all columns and tables to snake_case.
   - **Indexes**: Add index descriptors matching requirements:
     - `@@index([cabinetId, lastName, firstName])` on `Patient`
     - `@@index([cabinetId, startTime])` and `@@index([patientId])` on `Appointment`
     - `@@index([cabinetId, paymentDate])` on `Payment`

2. **Register Seeding command in package.json**:
   Add the Prisma config object at the bottom of `apps/api/package.json`:
   ```json
   "prisma": {
     "seed": "ts-node prisma/seed.ts"
   }
   ```

3. **Implement the Seeding script (`seed.ts`)**:
   Implement a script that deletes existing records to ensure idempotency and inserts mock data:
   - **Cabinet**: "Cabinet de Kinésithérapie Jasmine"
   - **Users**: 1 Praticien (Dr. Anis Ben Youssef, email `anis@kine.tn`, password hashed with `bcrypt`) and 1 Secrétaire (Cyrine Chaabouni, email `cyrine@kine.tn`).
   - **Patients**: 1 CNAM patient (Filière AP, with full ceiling parameters) and 1 Standard patient.
   - **Appointments**: Completed appointments, upcoming appointments, and a set of recurring sequences.
   - **Evolutions**: Evaluation note detailing pain level, exercises, and session objectives.
   - **Payments**: Standard payment of 50.000 DT using check method.

4. **Migration & Generation**:
   - Establish DB connection (using a local running Postgres instance or Neon branch).
   - Execute `npx prisma migrate dev --name init_schema` to run the migration and generate client bindings.

---

## Data Model Changes

All core tables defined in `architecture.md` Section 4 will be created:
- `cabinets`
- `users`
- `patients`
- `appointments`
- `evolutions`
- `payments`
- `documents`

---

## API Changes

- None.

---

## UI/UX Changes

- None.

---

## Security Considerations

Authentication.
- The seed script will securely hash the user passwords using `bcrypt` (work factor 10) instead of saving them as plain text.

Authorization.
- None.

Input validation.
- None.

Data protection.
- Ensure all cascade delete configurations are safe: deleting a `Cabinet` automatically purges all users, patients, and documents, preventing orphan leakage.

---

## Testing Strategy

Unit tests:
- None.

Integration tests:
- None.

Manual tests:
- **Prisma Schema Validation**: Run `npx prisma validate` inside `apps/api` to check that relation mappings are correct.
- **Migration test**: Execute `npx prisma migrate dev` to verify that constraints and indices compile into SQL without syntax errors.
- **Seeding check**: Execute `npx prisma db seed` and check that database tables contain mock records.
- **Prisma Studio test**: Execute `npx prisma studio` to verify visual data access.

---

## Risks

- **Connection timeouts**: If the database server is down or unreachable, the migration script will time out.
  *Mitigation*: Verify that PostgreSQL is running locally before calling the migrate script, and configure local connection timeouts in `.env`.
- **Bcrypt compilation errors**: `bcrypt` sometimes requires node-gyp compilation on specific Node/OS releases.
  *Mitigation*: We installed standard `bcrypt` but can fall back to `bcryptjs` if compilation issues occur in native libraries.

---

## Questions For CTO

- Are there specific cascade delete preferences for appointments or payments when archiving patients?
  *(Recommendation: Deleting a patient cascades to delete appointments, evolutions, and documents, but we should use `SET NULL` or restrict deletes on `payments` to preserve billing logs for accounting integrity. In this MVP schema, we cascade delete appointments and evolutions, but preserve payments records).*

---

STATUS:
WAITING_FOR_CTO_APPROVAL
