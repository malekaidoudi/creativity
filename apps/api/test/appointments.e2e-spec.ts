import 'reflect-metadata';
import { Test, TestingModule } from '@nestjs/testing';
import { INestApplication, ValidationPipe } from '@nestjs/common';
import request from 'supertest';
import { App } from 'supertest/types';
import cookieParser from 'cookie-parser';
import { AppModule } from './../src/app.module';
import { PrismaService } from './../src/prisma/prisma.service';
import { TransformInterceptor } from './../src/common/interceptors/transform.interceptor';
import { HttpExceptionFilter } from './../src/common/filters/http-exception.filter';

describe('AppointmentsController (e2e)', () => {
  let app: INestApplication<App>;
  let prisma: PrismaService;

  const pracEmail = `prac-appt-${Math.random().toString(36).substring(2, 8)}-${Date.now()}@kine.tn`;
  const secEmail = `sec-appt-${Math.random().toString(36).substring(2, 8)}-${Date.now()}@kine.tn`;
  let pracToken = '';
  let secToken = '';
  let cabinetId = '';
  let practitionerId = '';
  let patientId = '';

  beforeAll(async () => {
    const moduleFixture: TestingModule = await Test.createTestingModule({
      imports: [AppModule],
    }).compile();

    app = moduleFixture.createNestApplication();

    app.use(cookieParser());
    app.useGlobalInterceptors(new TransformInterceptor());
    app.useGlobalFilters(new HttpExceptionFilter());
    app.useGlobalPipes(
      new ValidationPipe({
        whitelist: true,
        transform: true,
        forbidNonWhitelisted: true,
      }),
    );
    app.setGlobalPrefix('v1');

    await app.init();

    prisma = app.get<PrismaService>(PrismaService);

    // 1. Register Practitioner (creates cabinet)
    const res = await request(app.getHttpServer()).post('/v1/auth/register').send({
      cabinetName: 'Cabinet Appointments E2E',
      firstName: 'Ahmed',
      lastName: 'Gharbi',
      email: pracEmail,
      password: 'Password123!',
    });

    pracToken = res.body.data.accessToken;
    cabinetId = res.body.data.user.cabinetId;
    practitionerId = res.body.data.user.id;

    // 2. Configure cabinet sessionTypes
    await prisma.cabinet.update({
      where: { id: cabinetId },
      data: {
        sessionTypes: [
          { name: 'Kiné générale', duration: 30, price: 40 },
          { name: 'Séance longue', duration: 60, price: 70 },
        ],
      },
    });

    // 3. Create Secretary user
    await request(app.getHttpServer()).post('/v1/cabinet/users').set('Authorization', `Bearer ${pracToken}`).send({
      email: secEmail,
      password: 'Password123!',
      firstName: 'Mariem',
      lastName: 'Trabelsi',
      role: 'SECRETAIRE',
    });

    // Login as Secretary
    const loginRes = await request(app.getHttpServer()).post('/v1/auth/login').send({
      email: secEmail,
      password: 'Password123!',
    });
    secToken = loginRes.body.data.accessToken;

    // 4. Create patient
    const patientRes = await request(app.getHttpServer())
      .post('/v1/patients')
      .set('Authorization', `Bearer ${pracToken}`)
      .send({
        firstName: 'Youssef',
        lastName: 'Mansour',
      });
    patientId = patientRes.body.data.id;
  });

  afterAll(async () => {
    if (prisma && cabinetId) {
      await prisma.appointment.deleteMany({
        where: { cabinetId },
      });
      await prisma.patient.deleteMany({
        where: { cabinetId },
      });
      await prisma.user.deleteMany({
        where: { cabinetId },
      });
      await prisma.cabinet.delete({
        where: { id: cabinetId },
      });
    }
    if (prisma) {
      await prisma.$disconnect();
    }
    if (app) {
      await app.close();
    }
  });

  describe('POST /v1/appointments', () => {
    it('should allow PRATICIEN to create an appointment', async () => {
      const startTime = '2026-06-15T09:00:00.000Z'; // Monday, 10:00 Tunis
      const endTime = '2026-06-15T09:30:00.000Z';

      const res = await request(app.getHttpServer())
        .post('/v1/appointments')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          patientId,
          practitionerId,
          startTime,
          endTime,
          sessionType: 'Kiné générale',
          notes: 'Premier rendez-vous',
        })
        .expect(201);

      expect(res.body.success).toBe(true);
      expect(res.body.data[0].notes).toBe('Premier rendez-vous');
      expect(res.body.data[0].status).toBe('SCHEDULED');
    });

    it('should allow SECRETAIRE to create an appointment', async () => {
      const startTime = '2026-06-15T10:00:00.000Z'; // Monday, 11:00 Tunis
      const endTime = '2026-06-15T10:30:00.000Z';

      const res = await request(app.getHttpServer())
        .post('/v1/appointments')
        .set('Authorization', `Bearer ${secToken}`)
        .send({
          patientId,
          practitionerId,
          startTime,
          endTime,
          sessionType: 'Kiné générale',
          notes: 'Rendez-vous par secrétaire',
        })
        .expect(201);

      expect(res.body.success).toBe(true);
      expect(res.body.data[0].notes).toBe('Rendez-vous par secrétaire');
    });

    it('should prevent creating appointment on a closed day (Sunday)', async () => {
      const startTime = '2026-06-14T09:00:00.000Z'; // Sunday
      const endTime = '2026-06-14T09:30:00.000Z';

      const res = await request(app.getHttpServer())
        .post('/v1/appointments')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          patientId,
          practitionerId,
          startTime,
          endTime,
          sessionType: 'Kiné générale',
        })
        .expect(400);

      expect(res.body.success).toBe(false);
      expect(res.body.error.message).toContain('fermé');
    });

    it('should prevent creating appointment outside opening hours', async () => {
      const startTime = '2026-06-15T06:00:00.000Z'; // 07:00 Tunis (opening at 08:00)
      const endTime = '2026-06-15T06:30:00.000Z';

      const res = await request(app.getHttpServer())
        .post('/v1/appointments')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          patientId,
          practitionerId,
          startTime,
          endTime,
          sessionType: 'Kiné générale',
        })
        .expect(400);

      expect(res.body.success).toBe(false);
      expect(res.body.error.message).toContain("horaires d'ouverture");
    });

    it('should prevent creating appointment with overlapping conflict', async () => {
      // Monday 10:00-10:30 UTC is already booked (from second test)
      const startTime = '2026-06-15T10:15:00.000Z';
      const endTime = '2026-06-15T10:45:00.000Z';

      const res = await request(app.getHttpServer())
        .post('/v1/appointments')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          patientId,
          practitionerId,
          startTime,
          endTime,
          sessionType: 'Kiné générale',
        })
        .expect(400);

      expect(res.body.success).toBe(false);
      expect(res.body.error.message).toContain('Conflit');
    });

    it('should support creating recurring weekly appointments', async () => {
      const startTime = '2026-06-15T12:00:00.000Z'; // Monday 13:00 Tunis
      const endTime = '2026-06-15T12:30:00.000Z';

      const res = await request(app.getHttpServer())
        .post('/v1/appointments')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          patientId,
          practitionerId,
          startTime,
          endTime,
          sessionType: 'Kiné générale',
          recurrenceFrequency: 'weekly',
          recurrenceCount: 3,
        })
        .expect(201);

      expect(res.body.success).toBe(true);
      expect(res.body.count).toBe(3);
      expect(res.body.data).toHaveLength(3);
    });

    it('should rollback transaction if any occurrence of recurring series fails', async () => {
      // Overlap on week 2:
      // Week 1: Monday June 15, 15:00 UTC
      // Week 2: Monday June 22, 15:00 UTC (We will block this time)
      // Week 3: Monday June 29, 15:00 UTC

      // Create booking for Week 2 first
      await prisma.appointment.create({
        data: {
          cabinetId,
          patientId,
          practitionerId,
          startTime: new Date('2026-06-22T15:00:00.000Z'),
          endTime: new Date('2026-06-22T15:30:00.000Z'),
          sessionType: 'Kiné générale',
          status: 'SCHEDULED',
        },
      });

      // Try creating recurring series that overlaps Week 2
      const startTime = '2026-06-15T15:00:00.000Z';
      const endTime = '2026-06-15T15:30:00.000Z';

      const res = await request(app.getHttpServer())
        .post('/v1/appointments')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          patientId,
          practitionerId,
          startTime,
          endTime,
          sessionType: 'Kiné générale',
          recurrenceFrequency: 'weekly',
          recurrenceCount: 3,
        })
        .expect(400);

      expect(res.body.success).toBe(false);
      expect(res.body.error.message).toContain('Conflit');

      // Check database to ensure no parts of this series were created (specifically Week 1 or Week 3)
      const appts = await prisma.appointment.findMany({
        where: {
          cabinetId,
          startTime: {
            in: [new Date('2026-06-15T15:00:00.000Z'), new Date('2026-06-29T15:00:00.000Z')],
          },
        },
      });
      expect(appts).toHaveLength(0);
    });
  });

  describe('GET /v1/appointments', () => {
    it('should return all appointments in the cabinet', async () => {
      const res = await request(app.getHttpServer())
        .get('/v1/appointments')
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.length).toBeGreaterThanOrEqual(2);
      expect(res.body.data[0].patient).toBeDefined();
      expect(res.body.data[0].practitioner).toBeDefined();
    });

    it('should support date range filtering', async () => {
      const res = await request(app.getHttpServer())
        .get('/v1/appointments')
        .query({
          startDate: '2026-06-15T00:00:00.000Z',
          endDate: '2026-06-15T23:59:59.000Z',
        })
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      // All single/recurring created for June 15 should match
      const allOn15th = res.body.data.every((a: any) => a.startTime.startsWith('2026-06-15'));
      expect(allOn15th).toBe(true);
    });

    it('should support filtering by recurrenceGroupId', async () => {
      const appt = await prisma.appointment.findFirst({
        where: { cabinetId, recurrenceGroupId: { not: null } },
      });
      expect(appt).toBeDefined();
      expect(appt?.recurrenceGroupId).toBeDefined();

      const res = await request(app.getHttpServer())
        .get('/v1/appointments')
        .query({ recurrenceGroupId: appt?.recurrenceGroupId })
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.length).toBe(3);
    });
  });

  describe('GET /v1/appointments/:id', () => {
    it('should retrieve details of an appointment', async () => {
      const list = await prisma.appointment.findMany({ where: { cabinetId } });
      const target = list[0];

      const res = await request(app.getHttpServer())
        .get(`/v1/appointments/${target.id}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.id).toBe(target.id);
    });

    it('should return 404 if appointment does not exist', async () => {
      await request(app.getHttpServer())
        .get('/v1/appointments/00000000-0000-0000-0000-000000000000')
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(404);
    });
  });

  describe('PATCH /v1/appointments/:id', () => {
    it('should allow PRATICIEN to update appointment details', async () => {
      const list = await prisma.appointment.findMany({ where: { cabinetId } });
      const target = list[0];

      const res = await request(app.getHttpServer())
        .patch(`/v1/appointments/${target.id}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          notes: 'Notes modifiées par praticien',
          status: 'CONFIRMED',
        })
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.notes).toBe('Notes modifiées par praticien');
      expect(res.body.data.status).toBe('CONFIRMED');
    });

    it('should allow SECRETAIRE to update appointment details', async () => {
      const list = await prisma.appointment.findMany({ where: { cabinetId } });
      const target = list[0];

      const res = await request(app.getHttpServer())
        .patch(`/v1/appointments/${target.id}`)
        .set('Authorization', `Bearer ${secToken}`)
        .send({
          notes: 'Notes modifiées par secrétaire',
        })
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.notes).toBe('Notes modifiées par secrétaire');
    });

    it('should enforce operating hours checks on updates', async () => {
      const list = await prisma.appointment.findMany({ where: { cabinetId } });
      const target = list[0];

      await request(app.getHttpServer())
        .patch(`/v1/appointments/${target.id}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          startTime: '2026-06-15T06:00:00.000Z', // Outside hours
          endTime: '2026-06-15T06:30:00.000Z',
        })
        .expect(400);
    });

    it('should allow updating the entire series of recurring appointments', async () => {
      const appt = await prisma.appointment.findFirst({
        where: { cabinetId, recurrenceGroupId: { not: null } },
      });
      const newNotes = 'Notes de la série modifiée';

      const res = await request(app.getHttpServer())
        .patch(`/v1/appointments/${appt?.id}`)
        .query({ changeSeries: 'true' })
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          notes: newNotes,
        })
        .expect(200);

      expect(res.body.success).toBe(true);

      const matched = await prisma.appointment.findMany({
        where: { recurrenceGroupId: appt?.recurrenceGroupId },
      });
      expect(matched.every((m) => m.notes === newNotes)).toBe(true);
    });
  });

  describe('DELETE /v1/appointments/:id', () => {
    it('should delete appointment successfully', async () => {
      const list = await prisma.appointment.findMany({ where: { cabinetId } });
      const target = list[0];

      const res = await request(app.getHttpServer())
        .delete(`/v1/appointments/${target.id}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);

      // Verify it's gone
      await request(app.getHttpServer())
        .get(`/v1/appointments/${target.id}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(404);
    });

    it('should delete the entire series of recurring appointments', async () => {
      const appt = await prisma.appointment.findFirst({
        where: { cabinetId, recurrenceGroupId: { not: null } },
      });

      const res = await request(app.getHttpServer())
        .delete(`/v1/appointments/${appt?.id}`)
        .query({ changeSeries: 'true' })
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);

      const matched = await prisma.appointment.findMany({
        where: { recurrenceGroupId: appt?.recurrenceGroupId },
      });
      expect(matched).toHaveLength(0);
    });
  });
});
