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

describe('EvolutionsController (e2e)', () => {
  let app: INestApplication<App>;
  let prisma: PrismaService;

  const pracEmail = `prac-${Math.random().toString(36).substring(2, 8)}-${Date.now()}@kine.tn`;
  const secEmail = `sec-${Math.random().toString(36).substring(2, 8)}-${Date.now()}@kine.tn`;
  let pracToken = '';
  let secToken = '';
  let cabinetId = '';
  let patientId = '';
  let appointmentId = '';
  let evolutionId = '';
  let practitionerId = '';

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

    // Register practitioner (creates cabinet)
    const res = await request(app.getHttpServer()).post('/v1/auth/register').send({
      cabinetName: 'Cabinet Evolutions E2E',
      firstName: 'Anis',
      lastName: 'Ben Youssef',
      email: pracEmail,
      password: 'Password123!',
    });

    pracToken = res.body.data.accessToken;
    cabinetId = res.body.data.user.cabinetId;
    practitionerId = res.body.data.user.id;

    // Create secretary user
    await request(app.getHttpServer()).post('/v1/cabinet/users').set('Authorization', `Bearer ${pracToken}`).send({
      email: secEmail,
      password: 'Password123!',
      firstName: 'Cyrine',
      lastName: 'Chaabouni',
      role: 'SECRETAIRE',
    });

    // Login as secretary
    const loginRes = await request(app.getHttpServer()).post('/v1/auth/login').send({
      email: secEmail,
      password: 'Password123!',
    });
    secToken = loginRes.body.data.accessToken;

    // Create patient for testing
    const patientRes = await request(app.getHttpServer())
      .post('/v1/patients')
      .set('Authorization', `Bearer ${pracToken}`)
      .send({
        firstName: 'Bassem',
        lastName: 'Zarrouk',
      });
    patientId = patientRes.body.data.id;

    // Create appointment directly in DB to avoid implementing appointments CRUD
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    const appointment = await prisma.appointment.create({
      data: {
        cabinetId,
        patientId,
        practitionerId,
        startTime: tomorrow,
        endTime: new Date(tomorrow.getTime() + 45 * 60 * 1000),
        sessionType: 'Kiné générale',
        status: 'SCHEDULED',
      },
    });
    appointmentId = appointment.id;
  });

  afterAll(async () => {
    if (prisma && cabinetId) {
      await prisma.evolution.deleteMany({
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
    }
    if (prisma) {
      await prisma.$disconnect();
    }
    if (app) {
      await app.close();
    }
  });

  describe('POST /v1/patients/:patientId/evolutions', () => {
    it('should allow PRATICIEN to create an evolution note', async () => {
      const res = await request(app.getHttpServer())
        .post(`/v1/patients/${patientId}/evolutions`)
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          appointmentId,
          objectives: 'Améliorer la flexion dorsale',
          exercises: 'Mobilisation passive, étirements',
          notes: 'Bonne participation du patient',
          painLevel: 4,
        })
        .expect(201);

      expect(res.body.success).toBe(true);
      expect(res.body.data.objectives).toBe('Améliorer la flexion dorsale');
      expect(res.body.data.painLevel).toBe(4);
      evolutionId = res.body.data.id;
    });

    it('should prevent SECRETAIRE from creating an evolution note', async () => {
      const res = await request(app.getHttpServer())
        .post(`/v1/patients/${patientId}/evolutions`)
        .set('Authorization', `Bearer ${secToken}`)
        .send({
          appointmentId,
          objectives: 'Secrétaire objectives',
        })
        .expect(403);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('FORBIDDEN');
    });
  });

  describe('GET /v1/patients/:patientId/evolutions', () => {
    it('should allow PRATICIEN to list patient evolution notes', async () => {
      const res = await request(app.getHttpServer())
        .get(`/v1/patients/${patientId}/evolutions`)
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data).toHaveLength(1);
      expect(res.body.data[0].objectives).toBe('Améliorer la flexion dorsale');
    });

    it('should prevent SECRETAIRE from listing patient evolution notes', async () => {
      const res = await request(app.getHttpServer())
        .get(`/v1/patients/${patientId}/evolutions`)
        .set('Authorization', `Bearer ${secToken}`)
        .expect(403);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('FORBIDDEN');
    });
  });

  describe('GET /v1/patients/:patientId/evolutions/:id', () => {
    it('should allow PRATICIEN to retrieve single evolution note', async () => {
      const res = await request(app.getHttpServer())
        .get(`/v1/patients/${patientId}/evolutions/${evolutionId}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.id).toBe(evolutionId);
      expect(res.body.data.exercises).toBe('Mobilisation passive, étirements');
    });

    it('should prevent SECRETAIRE from retrieving evolution note details', async () => {
      const res = await request(app.getHttpServer())
        .get(`/v1/patients/${patientId}/evolutions/${evolutionId}`)
        .set('Authorization', `Bearer ${secToken}`)
        .expect(403);

      expect(res.body.success).toBe(false);
    });
  });

  describe('PATCH /v1/patients/:patientId/evolutions/:id', () => {
    it('should allow PRATICIEN to update the note', async () => {
      const res = await request(app.getHttpServer())
        .patch(`/v1/patients/${patientId}/evolutions/${evolutionId}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          painLevel: 2,
          exercises: 'Mobilisation passive et squats légers',
        })
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.painLevel).toBe(2);
      expect(res.body.data.exercises).toBe('Mobilisation passive et squats légers');
    });

    it('should prevent SECRETAIRE from updating the note', async () => {
      const res = await request(app.getHttpServer())
        .patch(`/v1/patients/${patientId}/evolutions/${evolutionId}`)
        .set('Authorization', `Bearer ${secToken}`)
        .send({
          painLevel: 10,
        })
        .expect(403);

      expect(res.body.success).toBe(false);
    });
  });

  describe('DELETE /v1/patients/:patientId/evolutions/:id', () => {
    it('should prevent SECRETAIRE from deleting the note', async () => {
      const res = await request(app.getHttpServer())
        .delete(`/v1/patients/${patientId}/evolutions/${evolutionId}`)
        .set('Authorization', `Bearer ${secToken}`)
        .expect(403);

      expect(res.body.success).toBe(false);
    });

    it('should allow PRATICIEN to delete the note', async () => {
      const res = await request(app.getHttpServer())
        .delete(`/v1/patients/${patientId}/evolutions/${evolutionId}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);

      // Try fetching it again
      await request(app.getHttpServer())
        .get(`/v1/patients/${patientId}/evolutions/${evolutionId}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(404);
    });
  });
});
