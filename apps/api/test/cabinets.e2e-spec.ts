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

describe('CabinetsController (e2e)', () => {
  let app: INestApplication<App>;
  let prisma: PrismaService;

  const pracEmail = `prac-${Date.now()}@kine.tn`;
  const secEmail = `sec-${Date.now()}@kine.tn`;
  let pracToken = '';
  let secToken = '';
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

    // 1. Register primary practitioner
    const regRes = await request(app.getHttpServer()).post('/v1/auth/register').send({
      cabinetName: 'Cabinet Cabinet E2E',
      firstName: 'Anis',
      lastName: 'Ben Youssef',
      email: pracEmail,
      password: 'Password123!',
    });

    pracToken = regRes.body.data.accessToken;
    cabinetId = regRes.body.data.user.cabinetId;

    // 2. Create a secretary user inside the cabinet
    await request(app.getHttpServer()).post('/v1/cabinet/users').set('Authorization', `Bearer ${pracToken}`).send({
      email: secEmail,
      password: 'Password123!',
      firstName: 'Cyrine',
      lastName: 'Chaabouni',
      role: 'SECRETAIRE',
    });

    // 3. Login as secretary to get token
    const loginRes = await request(app.getHttpServer()).post('/v1/auth/login').send({
      email: secEmail,
      password: 'Password123!',
    });
    secToken = loginRes.body.data.accessToken;
  });

  afterAll(async () => {
    if (prisma) {
      await prisma.user.deleteMany({
        where: { cabinetId },
      });
      await prisma.cabinet.delete({
        where: { id: cabinetId },
      });
      await prisma.$disconnect();
    }
    if (app) {
      await app.close();
    }
  });

  describe('GET /v1/cabinet', () => {
    it('should allow practitioner to get cabinet settings', async () => {
      const res = await request(app.getHttpServer())
        .get('/v1/cabinet')
        .set('Authorization', `Bearer ${pracToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.id).toBe(cabinetId);
      expect(res.body.data.name).toBe('Cabinet Cabinet E2E');
    });

    it('should allow secretary to get cabinet settings', async () => {
      const res = await request(app.getHttpServer())
        .get('/v1/cabinet')
        .set('Authorization', `Bearer ${secToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.id).toBe(cabinetId);
      expect(res.body.data.name).toBe('Cabinet Cabinet E2E');
    });

    it('should block unauthenticated requests', async () => {
      const res = await request(app.getHttpServer()).get('/v1/cabinet').expect(401);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('UNAUTHORIZED');
    });
  });

  describe('PATCH /v1/cabinet', () => {
    it('should allow practitioner to update settings successfully', async () => {
      const updatePayload = {
        name: 'Cabinet Updated Clinic',
        address: '123 Avenue de la République, Tunis',
        phone: '+21671000000',
        email: 'info@cabinetupdated.tn',
        logoUrl: 'https://cabinetupdated.tn/logo.png',
        openingHours: {
          Monday: '08:00-18:00',
          Tuesday: '08:00-18:00',
        },
        sessionTypes: [
          {
            name: 'Rééducation fonctionnelle',
            duration: 45,
            price: 40.5,
          },
        ],
      };

      const res = await request(app.getHttpServer())
        .patch('/v1/cabinet')
        .set('Authorization', `Bearer ${pracToken}`)
        .send(updatePayload)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.name).toBe(updatePayload.name);
      expect(res.body.data.address).toBe(updatePayload.address);
      expect(res.body.data.phone).toBe(updatePayload.phone);
      expect(res.body.data.email).toBe(updatePayload.email);
      expect(res.body.data.logoUrl).toBe(updatePayload.logoUrl);
      expect(res.body.data.openingHours).toEqual(updatePayload.openingHours);
      expect(res.body.data.sessionTypes).toEqual(updatePayload.sessionTypes);
    });

    it('should prevent secretary from updating cabinet settings', async () => {
      const res = await request(app.getHttpServer())
        .patch('/v1/cabinet')
        .set('Authorization', `Bearer ${secToken}`)
        .send({
          name: 'Secretary Rebellion Cabinet Name',
        })
        .expect(403);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('FORBIDDEN');
    });

    it('should validate inputs using DTO rules and return 400 for bad data', async () => {
      // Test invalid session duration (< 5 mins)
      let res = await request(app.getHttpServer())
        .patch('/v1/cabinet')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          sessionTypes: [
            {
              name: 'Too short session',
              duration: 2,
              price: 30,
            },
          ],
        })
        .expect(400);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('VALIDATION_ERROR');

      // Test invalid session price (negative price)
      res = await request(app.getHttpServer())
        .patch('/v1/cabinet')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          sessionTypes: [
            {
              name: 'Negative price session',
              duration: 30,
              price: -10,
            },
          ],
        })
        .expect(400);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('VALIDATION_ERROR');

      // Test invalid email format
      res = await request(app.getHttpServer())
        .patch('/v1/cabinet')
        .set('Authorization', `Bearer ${pracToken}`)
        .send({
          email: 'not-an-email',
        })
        .expect(400);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('VALIDATION_ERROR');
    });
  });
});
