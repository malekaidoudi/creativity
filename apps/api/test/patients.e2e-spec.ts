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

describe('PatientsController (e2e)', () => {
  let app: INestApplication<App>;
  let prisma: PrismaService;

  const randomSuffix = Math.random().toString(36).substring(2, 8);
  const pracEmail = `prac-${randomSuffix}-${Date.now()}@kine.tn`;
  const secEmail = `sec-${randomSuffix}-${Date.now()}@kine.tn`;
  let pracToken = '';
  let secToken = '';
  let cabinetId = '';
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

    // Register practitioner (creates cabinet)
    const res = await request(app.getHttpServer()).post('/v1/auth/register').send({
      cabinetName: 'Cabinet Patients E2E',
      firstName: 'Anis',
      lastName: 'Ben Youssef',
      email: pracEmail,
      password: 'Password123!',
    });

    pracToken = res.body.data.accessToken;
    cabinetId = res.body.data.user.cabinetId;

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
  });

  afterAll(async () => {
    if (prisma && cabinetId) {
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

  describe('POST /v1/patients', () => {
    it('should allow PRATICIEN to create patient with medical data', async () => {
      const res = await request(app.getHttpServer())
        .post('/v1/patients')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          firstName: 'Mohamed',
          lastName: 'Trabelsi',
          birthDate: '1980-05-15',
          phone: '+216 98 123 456',
          email: 'mohamed.trabelsi@email.tn',
          address: 'La Marsa, Tunis',
          profession: 'Enseignant',
          cnamNumber: '12345678-90',
          cnamFiliere: 'AP',
          cnamCeiling: 250,
          anamnesis: 'Lombalgie chronique',
          initialEvaluation: { painScale: 7 },
        })
        .expect(201);

      expect(res.body.success).toBe(true);
      expect(res.body.data.firstName).toBe('Mohamed');
      expect(res.body.data.anamnesis).toBe('Lombalgie chronique');
      expect(res.body.data.initialEvaluation).toEqual({ painScale: 7 });
      expect(res.body.data.cnamCeiling).toBe(250);
      patientId = res.body.data.id;
    });

    it('should throw FORBIDDEN if SECRETAIRE attempts to create patient with medical data', async () => {
      const res = await request(app.getHttpServer())
        .post('/v1/patients')
        .set('Authorization', `Bearer ${secToken}`)
        .send({
          firstName: 'Illegal',
          lastName: 'Patient',
          anamnesis: 'Secretaries cannot save medical details',
        })
        .expect(403);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('FORBIDDEN');
    });

    it('should allow SECRETAIRE to create patient without medical data', async () => {
      const res = await request(app.getHttpServer())
        .post('/v1/patients')
        .set('Authorization', `Bearer ${secToken}`)
        .send({
          firstName: 'Amel',
          lastName: 'Gharbi',
          phone: '+216 22 987 654',
        })
        .expect(201);

      expect(res.body.success).toBe(true);
      expect(res.body.data.firstName).toBe('Amel');
      expect(res.body.data.anamnesis).toBeUndefined();
      expect(res.body.data.initialEvaluation).toBeUndefined();
    });
  });

  describe('GET /v1/patients', () => {
    it('should allow PRATICIEN to see all patient details including medical data', async () => {
      const res = await request(app.getHttpServer())
        .get('/v1/patients')
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data).toHaveLength(2);
      const mohamed = res.body.data.find((p: any) => p.firstName === 'Mohamed');
      expect(mohamed.anamnesis).toBe('Lombalgie chronique');
      expect(mohamed.initialEvaluation).toEqual({ painScale: 7 });
    });

    it('should allow SECRETAIRE to see patient list but strip medical data', async () => {
      const res = await request(app.getHttpServer())
        .get('/v1/patients')
        .set('Authorization', `Bearer ${secToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      const mohamed = res.body.data.find((p: any) => p.firstName === 'Mohamed');
      expect(mohamed.firstName).toBe('Mohamed');
      expect(mohamed.anamnesis).toBeUndefined();
      expect(mohamed.initialEvaluation).toBeUndefined();
    });

    it('should support search query parameter', async () => {
      const res = await request(app.getHttpServer())
        .get('/v1/patients')
        .set('Authorization', `Bearer ${pracToken}`)
        .query({ search: 'Trabelsi' })
        .expect(200);

      expect(res.body.data).toHaveLength(1);
      expect(res.body.data[0].lastName).toBe('Trabelsi');
    });

    it('should support isCnam query parameter', async () => {
      const res = await request(app.getHttpServer())
        .get('/v1/patients')
        .set('Authorization', `Bearer ${pracToken}`)
        .query({ isCnam: true })
        .expect(200);

      expect(res.body.data).toHaveLength(1);
      expect(res.body.data[0].cnamNumber).toBe('12345678-90');
    });
  });

  describe('GET /v1/patients/:id', () => {
    it('should return patient details with medical data for PRATICIEN', async () => {
      const res = await request(app.getHttpServer())
        .get(`/v1/patients/${patientId}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.anamnesis).toBe('Lombalgie chronique');
      expect(res.body.data.initialEvaluation).toEqual({ painScale: 7 });
    });

    it('should return patient details with stripped medical data for SECRETAIRE', async () => {
      const res = await request(app.getHttpServer())
        .get(`/v1/patients/${patientId}`)
        .set('Authorization', `Bearer ${secToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.firstName).toBe('Mohamed');
      expect(res.body.data.anamnesis).toBeUndefined();
      expect(res.body.data.initialEvaluation).toBeUndefined();
    });
  });

  describe('PATCH /v1/patients/:id', () => {
    it('should allow PRATICIEN to update medical data', async () => {
      const res = await request(app.getHttpServer())
        .patch(`/v1/patients/${patientId}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          anamnesis: 'Lombalgie chronique modérée',
        })
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.anamnesis).toBe('Lombalgie chronique modérée');
    });

    it('should throw FORBIDDEN if SECRETAIRE attempts to update medical data', async () => {
      const res = await request(app.getHttpServer())
        .patch(`/v1/patients/${patientId}`)
        .set('Authorization', `Bearer ${secToken}`)
        .send({
          anamnesis: 'Hack attempts',
        })
        .expect(403);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('FORBIDDEN');
    });

    it('should allow SECRETAIRE to update non-medical data', async () => {
      const res = await request(app.getHttpServer())
        .patch(`/v1/patients/${patientId}`)
        .set('Authorization', `Bearer ${secToken}`)
        .send({
          phone: '+216 99 999 999',
        })
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.phone).toBe('+216 99 999 999');
      expect(res.body.data.anamnesis).toBeUndefined();
    });
  });

  describe('DELETE /v1/patients/:id', () => {
    it('should throw FORBIDDEN if SECRETAIRE attempts to delete patient', async () => {
      const res = await request(app.getHttpServer())
        .delete(`/v1/patients/${patientId}`)
        .set('Authorization', `Bearer ${secToken}`)
        .expect(403);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('FORBIDDEN');
    });

    it('should allow PRATICIEN to delete patient', async () => {
      const res = await request(app.getHttpServer())
        .delete(`/v1/patients/${patientId}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);

      // Verify patient is gone
      await request(app.getHttpServer())
        .get(`/v1/patients/${patientId}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(404);
    });
  });
});
