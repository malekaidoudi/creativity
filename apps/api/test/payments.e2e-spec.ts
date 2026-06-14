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
import { PaymentMethod } from '@prisma/client';

describe('PaymentsController (e2e)', () => {
  let app: INestApplication<App>;
  let prisma: PrismaService;

  const pracEmail = `prac-pay-${Math.random().toString(36).substring(2, 8)}-${Date.now()}@kine.tn`;
  const secEmail = `sec-pay-${Math.random().toString(36).substring(2, 8)}-${Date.now()}@kine.tn`;
  let pracToken = '';
  let secToken = '';
  let cabinetId = '';
  let practitionerId = '';
  let patientId = '';
  let otherCabinetPatientId = '';
  let appointmentId = '';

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
      cabinetName: 'Cabinet Payments E2E',
      firstName: 'Imen',
      lastName: 'Ben Ali',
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
        sessionTypes: [{ name: 'Rééducation', duration: 30, price: 45 }],
      },
    });

    // 3. Create Secretary user
    await request(app.getHttpServer()).post('/v1/cabinet/users').set('Authorization', `Bearer ${pracToken}`).send({
      email: secEmail,
      password: 'Password123!',
      firstName: 'Sonia',
      lastName: 'Dridi',
      role: 'SECRETAIRE',
    });

    // Login as Secretary to get their token
    const loginRes = await request(app.getHttpServer()).post('/v1/auth/login').send({
      email: secEmail,
      password: 'Password123!',
    });
    secToken = loginRes.body.data.accessToken;

    // 4. Create a Patient in the main cabinet
    const patRes = await request(app.getHttpServer())
      .post('/v1/patients')
      .set('Authorization', `Bearer ${pracToken}`)
      .send({
        firstName: 'Firas',
        lastName: 'Mansour',
        email: 'firas.mansour@gmail.com',
      });
    patientId = patRes.body.data.id;

    // 5. Create an Appointment for that patient
    const appt = await prisma.appointment.create({
      data: {
        cabinetId,
        patientId,
        practitionerId,
        startTime: new Date('2026-07-01T10:00:00.000Z'),
        endTime: new Date('2026-07-01T10:30:00.000Z'),
        sessionType: 'Rééducation',
        status: 'CONFIRMED',
      },
    });
    appointmentId = appt.id;

    // 6. Create another cabinet and another patient for cross-cabinet security checks
    const otherCabinet = await prisma.cabinet.create({
      data: { name: 'Other Cabinet' },
    });
    const otherPatient = await prisma.patient.create({
      data: {
        cabinetId: otherCabinet.id,
        firstName: 'Salma',
        lastName: 'Trabelsi',
      },
    });
    otherCabinetPatientId = otherPatient.id;
  });

  afterAll(async () => {
    // Clean up created test entities
    await prisma.payment.deleteMany({
      where: { cabinetId },
    });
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
    await app.close();
  });

  describe('POST /v1/payments', () => {
    it('should allow PRATICIEN to create a payment', async () => {
      const res = await request(app.getHttpServer())
        .post('/v1/payments')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          patientId,
          amount: 45.0,
          paymentMethod: PaymentMethod.ESPECES,
          notes: 'Payé cash',
        });

      expect(res.status).toBe(201);
      expect(res.body.data).toBeDefined();
      expect(Number(res.body.data.amount)).toBe(45.0);
      expect(res.body.data.paymentMethod).toBe(PaymentMethod.ESPECES);
      expect(res.body.data.patient.id).toBe(patientId);
    });

    it('should allow SECRETAIRE to create a payment', async () => {
      const res = await request(app.getHttpServer())
        .post('/v1/payments')
        .set('Authorization', `Bearer ${secToken}`)
        .send({
          patientId,
          amount: 45.0,
          paymentMethod: PaymentMethod.CHEQUE,
          notes: 'Reçu par chèque',
        });

      expect(res.status).toBe(201);
      expect(res.body.data.paymentMethod).toBe(PaymentMethod.CHEQUE);
    });

    it('should reject unauthenticated requests', async () => {
      const res = await request(app.getHttpServer()).post('/v1/payments').send({
        patientId,
        amount: 45.0,
        paymentMethod: PaymentMethod.ESPECES,
      });

      expect(res.status).toBe(401);
    });

    it('should validate inputs schema (amount, methods)', async () => {
      const res = await request(app.getHttpServer())
        .post('/v1/payments')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          patientId,
          amount: -5.0,
          paymentMethod: 'INVALID_METHOD',
        });

      expect(res.status).toBe(400);
    });

    it('should reject creating payment for a patient not in the cabinet', async () => {
      const res = await request(app.getHttpServer())
        .post('/v1/payments')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          patientId: otherCabinetPatientId,
          amount: 45.0,
          paymentMethod: PaymentMethod.ESPECES,
        });

      expect(res.status).toBe(404);
    });

    it('should check patient-appointment match constraints', async () => {
      // Create another patient in same cabinet
      const patRes = await request(app.getHttpServer())
        .post('/v1/patients')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          firstName: 'Anis',
          lastName: 'Mabrouk',
        });
      const otherPatientId = patRes.body.data.id;

      // Try creating a payment linking otherPatientId to appointmentId (which belongs to patientId)
      const res = await request(app.getHttpServer())
        .post('/v1/payments')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          patientId: otherPatientId,
          appointmentId,
          amount: 45.0,
          paymentMethod: PaymentMethod.ESPECES,
        });

      expect(res.status).toBe(400);
      expect(res.body.error?.message).toContain('correspond pas');
    });
  });

  describe('GET /v1/payments', () => {
    it('should return all payments in the cabinet', async () => {
      const res = await request(app.getHttpServer()).get('/v1/payments').set('Authorization', `Bearer ${pracToken}`);

      expect(res.status).toBe(200);
      expect(Array.isArray(res.body.data)).toBe(true);
      expect(res.body.data.length).toBeGreaterThanOrEqual(2);
    });

    it('should support filtering by patientId', async () => {
      const res = await request(app.getHttpServer())
        .get(`/v1/payments?patientId=${patientId}`)
        .set('Authorization', `Bearer ${pracToken}`);

      expect(res.status).toBe(200);
      expect(res.body.data.every((p: any) => p.patientId === patientId)).toBe(true);
    });

    it('should support date range filtering', async () => {
      const res = await request(app.getHttpServer())
        .get(`/v1/payments?startDate=2026-01-01T00:00:00.000Z&endDate=2026-12-31T23:59:59.000Z`)
        .set('Authorization', `Bearer ${pracToken}`);

      expect(res.status).toBe(200);
    });

    it('should support filtering by paymentMethod', async () => {
      const res = await request(app.getHttpServer())
        .get(`/v1/payments?paymentMethod=${PaymentMethod.CHEQUE}`)
        .set('Authorization', `Bearer ${pracToken}`);

      expect(res.status).toBe(200);
      expect(res.body.data.every((p: any) => p.paymentMethod === PaymentMethod.CHEQUE)).toBe(true);
    });
  });

  describe('GET /v1/payments/:id', () => {
    it('should retrieve details of a payment', async () => {
      // Get all first to obtain an ID
      const list = await request(app.getHttpServer()).get('/v1/payments').set('Authorization', `Bearer ${pracToken}`);
      const payId = list.body.data[0].id;

      const res = await request(app.getHttpServer())
        .get(`/v1/payments/${payId}`)
        .set('Authorization', `Bearer ${pracToken}`);

      expect(res.status).toBe(200);
      expect(res.body.data.id).toBe(payId);
    });

    it('should return 404 if payment does not exist', async () => {
      const badId = '44444444-4444-4444-4444-444444444444';
      const res = await request(app.getHttpServer())
        .get(`/v1/payments/${badId}`)
        .set('Authorization', `Bearer ${pracToken}`);

      expect(res.status).toBe(404);
    });
  });

  describe('PATCH /v1/payments/:id', () => {
    it('should allow updating amount or payment method', async () => {
      const list = await request(app.getHttpServer()).get('/v1/payments').set('Authorization', `Bearer ${pracToken}`);
      const payId = list.body.data[0].id;

      const res = await request(app.getHttpServer())
        .patch(`/v1/payments/${payId}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          amount: 99.5,
          paymentMethod: PaymentMethod.CNAM,
          isCnam: true,
          cnamReference: 'CNAM-REF-12345',
        });

      expect(res.status).toBe(200);
      expect(Number(res.body.data.amount)).toBe(99.5);
      expect(res.body.data.paymentMethod).toBe(PaymentMethod.CNAM);
      expect(res.body.data.isCnam).toBe(true);
      expect(res.body.data.cnamReference).toBe('CNAM-REF-12345');
    });
  });

  describe('DELETE /v1/payments/:id', () => {
    it('should delete payment successfully', async () => {
      const list = await request(app.getHttpServer()).get('/v1/payments').set('Authorization', `Bearer ${pracToken}`);
      const payId = list.body.data[0].id;

      const res = await request(app.getHttpServer())
        .delete(`/v1/payments/${payId}`)
        .set('Authorization', `Bearer ${pracToken}`);

      expect(res.status).toBe(200);
      expect(res.body.success).toBe(true);

      // Verify not found after delete
      const checkRes = await request(app.getHttpServer())
        .get(`/v1/payments/${payId}`)
        .set('Authorization', `Bearer ${pracToken}`);
      expect(checkRes.status).toBe(404);
    });
  });
});
