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

describe('UsersController (e2e)', () => {
  let app: INestApplication<App>;
  let prisma: PrismaService;

  const randomSuffix = Math.random().toString(36).substring(2, 8);
  const pracEmail = `prac-${randomSuffix}-${Date.now()}@kine.tn`;
  const secEmail = `sec-${randomSuffix}-${Date.now()}@kine.tn`;
  let pracToken = '';
  let secToken = '';
  let secId = '';
  let pracId = '';
  let cabinetId = '';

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

    // Register primary practitioner
    const res = await request(app.getHttpServer()).post('/v1/auth/register').send({
      cabinetName: 'Cabinet Users E2E',
      firstName: 'Anis',
      lastName: 'Ben Youssef',
      email: pracEmail,
      password: 'Password123!',
    });

    pracToken = res.body.data.accessToken;
    pracId = res.body.data.user.id;
    cabinetId = res.body.data.user.cabinetId;
  });

  afterAll(async () => {
    if (prisma && cabinetId) {
      // Clean up test data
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

  describe('POST /v1/cabinet/users', () => {
    it('should allow practitioner to create a secretary user', async () => {
      const res = await request(app.getHttpServer())
        .post('/v1/cabinet/users')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          email: secEmail,
          password: 'Password123!',
          firstName: 'Cyrine',
          lastName: 'Chaabouni',
          role: 'SECRETAIRE',
        })
        .expect(201);

      expect(res.body.success).toBe(true);
      expect(res.body.data.email).toBe(secEmail);
      expect(res.body.data.role).toBe('SECRETAIRE');
      secId = res.body.data.id;
    });

    it('should throw forbidden if unauthorized user tries to create a user', async () => {
      // First get secretary token by logging in
      const loginRes = await request(app.getHttpServer()).post('/v1/auth/login').send({
        email: secEmail,
        password: 'Password123!',
      });
      secToken = loginRes.body.data.accessToken;

      // Try creating user as secretary
      const res = await request(app.getHttpServer())
        .post('/v1/cabinet/users')
        .set('Authorization', `Bearer ${secToken}`)
        .send({
          email: `fail-${Date.now()}@kine.tn`,
          password: 'Password123!',
          firstName: 'Fail',
          lastName: 'User',
          role: 'SECRETAIRE',
        })
        .expect(403);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('FORBIDDEN');
    });
  });

  describe('GET /v1/cabinet/users', () => {
    it('should allow practitioner to list cabinet users', async () => {
      const res = await request(app.getHttpServer())
        .get('/v1/cabinet/users')
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data).toHaveLength(2); // Practitioner + Secretary
    });

    it('should throw forbidden for secretary', async () => {
      const res = await request(app.getHttpServer())
        .get('/v1/cabinet/users')
        .set('Authorization', `Bearer ${secToken}`)
        .expect(403);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('FORBIDDEN');
    });
  });

  describe('PATCH /v1/cabinet/users/:id', () => {
    it('should allow practitioner to update secretary details', async () => {
      const res = await request(app.getHttpServer())
        .patch(`/v1/cabinet/users/${secId}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          firstName: 'Cyrine Updated',
        })
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.firstName).toBe('Cyrine Updated');
    });
  });

  describe('DELETE /v1/cabinet/users/:id', () => {
    it('should prevent practitioner from deactivating themselves (self-deactivation)', async () => {
      const res = await request(app.getHttpServer())
        .delete(`/v1/cabinet/users/${pracId}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(400);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('BAD_REQUEST');
      expect(res.body.error.message).toContain('propre compte');
    });

    it('should allow deactivating secretary user', async () => {
      const res = await request(app.getHttpServer())
        .delete(`/v1/cabinet/users/${secId}`)
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.isActive).toBe(false);

      // Disabled user shouldn't be able to login
      await request(app.getHttpServer())
        .post('/v1/auth/login')
        .send({
          email: secEmail,
          password: 'Password123!',
        })
        .expect(401);
    });
  });
});
