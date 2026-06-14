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

describe('AuthController (e2e)', () => {
  let app: INestApplication<App>;
  let prisma: PrismaService;
  const testEmail = `temp-${Date.now()}@kine.tn`;
  let accessToken = '';
  let refreshTokenCookie = '';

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
  });

  afterAll(async () => {
    if (prisma) {
      // Clean up the created test user and cabinet
      const user = await prisma.user.findUnique({
        where: { email: testEmail },
      });
      if (user) {
        await prisma.user.delete({ where: { id: user.id } });
        await prisma.cabinet.delete({ where: { id: user.cabinetId } });
      }
      await prisma.$disconnect();
    }
    if (app) {
      await app.close();
    }
  });

  describe('/v1/auth/register (POST)', () => {
    it('should register a new cabinet and practitioner user, return tokens', async () => {
      const res = await request(app.getHttpServer())
        .post('/v1/auth/register')
        .send({
          cabinetName: 'Cabinet E2E Test',
          firstName: 'E2E',
          lastName: 'Practitioner',
          email: testEmail,
          password: 'Password123!',
        })
        .expect(201);

      expect(res.body.success).toBe(true);
      expect(res.body.data.accessToken).toBeDefined();
      expect(res.body.data.user.email).toBe(testEmail);
      expect(res.body.data.user.role).toBe('PRATICIEN');

      accessToken = res.body.data.accessToken;

      const cookies = res.headers['set-cookie'];
      expect(cookies).toBeDefined();
      const refreshCookie = cookies.find((c: string) => c.startsWith('refresh_token='));
      expect(refreshCookie).toBeDefined();
      refreshTokenCookie = refreshCookie.split(';')[0];
    });

    it('should fail registration if email already exists', async () => {
      const res = await request(app.getHttpServer())
        .post('/v1/auth/register')
        .send({
          cabinetName: 'Cabinet E2E Test Duplicate',
          firstName: 'E2E',
          lastName: 'Practitioner',
          email: testEmail,
          password: 'Password123!',
        })
        .expect(400);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('BAD_REQUEST');
      expect(res.body.error.message).toContain('email existe déjà');
    });
  });

  describe('/v1/auth/login (POST)', () => {
    it('should fail login with invalid password', async () => {
      const res = await request(app.getHttpServer())
        .post('/v1/auth/login')
        .send({
          email: testEmail,
          password: 'wrongpassword',
        })
        .expect(401);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('UNAUTHORIZED');
    });

    it('should login successfully with valid credentials and return tokens', async () => {
      const res = await request(app.getHttpServer())
        .post('/v1/auth/login')
        .send({
          email: testEmail,
          password: 'Password123!',
        })
        .expect(201);

      expect(res.body.success).toBe(true);
      expect(res.body.data.accessToken).toBeDefined();
      expect(res.body.data.user.email).toBe(testEmail);

      accessToken = res.body.data.accessToken;
      const cookies = res.headers['set-cookie'];
      const refreshCookie = cookies.find((c: string) => c.startsWith('refresh_token='));
      refreshTokenCookie = refreshCookie.split(';')[0];
    });
  });

  describe('/v1/auth/me (GET)', () => {
    it('should throw unauthorized without token', async () => {
      const res = await request(app.getHttpServer()).get('/v1/auth/me').expect(401);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('UNAUTHORIZED');
    });

    it('should return user profile info when bearer token is provided', async () => {
      const res = await request(app.getHttpServer())
        .get('/v1/auth/me')
        .set('Authorization', `Bearer ${accessToken}`)
        .expect(200);

      expect(res.body.success).toBe(true);
      expect(res.body.data.user.email).toBe(testEmail);
    });
  });

  describe('/v1/auth/refresh (POST)', () => {
    it('should return a new access token when refresh cookie is provided', async () => {
      const res = await request(app.getHttpServer())
        .post('/v1/auth/refresh')
        .set('Cookie', [refreshTokenCookie])
        .expect(201);

      expect(res.body.success).toBe(true);
      expect(res.body.data.accessToken).toBeDefined();
    });

    it('should throw unauthorized if refresh token cookie is missing', async () => {
      const res = await request(app.getHttpServer()).post('/v1/auth/refresh').expect(401);

      expect(res.body.success).toBe(false);
      expect(res.body.error.code).toBe('UNAUTHORIZED');
    });
  });

  describe('/v1/auth/logout (POST)', () => {
    it('should clear refresh token cookie', async () => {
      const res = await request(app.getHttpServer()).post('/v1/auth/logout').expect(201);

      expect(res.body.success).toBe(true);
      const cookies = res.headers['set-cookie'];
      expect(cookies).toBeDefined();
      const refreshCookie = cookies.find((c: string) => c.startsWith('refresh_token='));
      expect(refreshCookie).toMatch(/Max-Age=0|Expires=Thu, 01 Jan 1970/);
    });
  });
});
