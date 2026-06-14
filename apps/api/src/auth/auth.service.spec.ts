import { Test, TestingModule } from '@nestjs/testing';
import { JwtService } from '@nestjs/jwt';
import { ConfigService } from '@nestjs/config';
import { BadRequestException, UnauthorizedException } from '@nestjs/common';
import * as bcrypt from 'bcryptjs';
import { AuthService } from './auth.service';
import { PrismaService } from '../prisma/prisma.service';

describe('AuthService', () => {
  let service: AuthService;
  let jwt: JwtService;

  const mockPrismaService = {
    user: {
      findUnique: jest.fn(),
      update: jest.fn(),
    },
    cabinet: {
      create: jest.fn(),
    },
    $transaction: jest.fn((cb) => cb(mockPrismaService)),
  };

  const mockJwtService = {
    sign: jest.fn().mockReturnValue('mock_token'),
    verify: jest.fn().mockReturnValue({ sub: 'user_id', email: 'test@kine.tn', cabinetId: 'cabinet_id' }),
  };

  const mockConfigService = {
    get: jest.fn((key) => {
      if (key === 'jwt.secret') return 'secret';
      if (key === 'jwt.refreshSecret') return 'refreshSecret';
      if (key === 'jwt.expiresIn') return '15m';
      if (key === 'jwt.refreshExpiresIn') return '7d';
      return null;
    }),
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [
        AuthService,
        { provide: PrismaService, useValue: mockPrismaService },
        { provide: JwtService, useValue: mockJwtService },
        { provide: ConfigService, useValue: mockConfigService },
      ],
    }).compile();

    service = module.get<AuthService>(AuthService);
    jwt = module.get<JwtService>(JwtService);

    jest.clearAllMocks();
  });

  it('should be defined', () => {
    expect(service).toBeDefined();
  });

  describe('register', () => {
    it('should throw BadRequestException if user email already exists', async () => {
      mockPrismaService.user.findUnique.mockResolvedValue({ id: 'existing' });

      await expect(
        service.register({
          cabinetName: 'Cabinet test',
          firstName: 'Anis',
          lastName: 'Ben Youssef',
          email: 'anis@kine.tn',
          password: 'Password123!',
        }),
      ).rejects.toThrow(BadRequestException);
    });

    it('should create cabinet and user inside transaction and return tokens', async () => {
      mockPrismaService.user.findUnique.mockResolvedValue(null);

      const mockUser = {
        id: 'user_uuid',
        email: 'anis@kine.tn',
        firstName: 'Anis',
        lastName: 'Ben Youssef',
        role: 'PRATICIEN',
        isActive: true,
        cabinetId: 'cabinet_uuid',
      };

      mockPrismaService.$transaction.mockImplementation(async () => {
        return {
          cabinet: { id: 'cabinet_uuid', name: 'Cabinet test' },
          user: mockUser,
        };
      });

      const result = await service.register({
        cabinetName: 'Cabinet test',
        firstName: 'Anis',
        lastName: 'Ben Youssef',
        email: 'anis@kine.tn',
        password: 'Password123!',
      });

      expect(result.accessToken).toBe('mock_token');
      expect(result.user.email).toBe('anis@kine.tn');
      expect(result.user.role).toBe('PRATICIEN');
    });
  });

  describe('login', () => {
    it('should throw UnauthorizedException if user not found', async () => {
      mockPrismaService.user.findUnique.mockResolvedValue(null);

      await expect(
        service.login({
          email: 'wrong@kine.tn',
          password: 'wrongpassword',
        }),
      ).rejects.toThrow(UnauthorizedException);
    });

    it('should throw UnauthorizedException if user is inactive', async () => {
      mockPrismaService.user.findUnique.mockResolvedValue({
        id: 'user_id',
        email: 'anis@kine.tn',
        passwordHash: 'hashed',
        isActive: false,
      });

      await expect(
        service.login({
          email: 'anis@kine.tn',
          password: 'Password123!',
        }),
      ).rejects.toThrow(UnauthorizedException);
    });

    it('should throw UnauthorizedException if password mismatch', async () => {
      const passwordHash = await bcrypt.hash('correctpassword', 10);
      mockPrismaService.user.findUnique.mockResolvedValue({
        id: 'user_id',
        email: 'anis@kine.tn',
        passwordHash,
        isActive: true,
        firstName: 'Anis',
        lastName: 'Ben Youssef',
        role: 'PRATICIEN',
        cabinetId: 'cabinet_id',
      });

      await expect(
        service.login({
          email: 'anis@kine.tn',
          password: 'wrongpassword',
        }),
      ).rejects.toThrow(UnauthorizedException);
    });

    it('should login and return tokens if password matches', async () => {
      const passwordHash = await bcrypt.hash('correctpassword', 10);
      mockPrismaService.user.findUnique.mockResolvedValue({
        id: 'user_id',
        email: 'anis@kine.tn',
        passwordHash,
        isActive: true,
        firstName: 'Anis',
        lastName: 'Ben Youssef',
        role: 'PRATICIEN',
        cabinetId: 'cabinet_id',
      });

      const result = await service.login({
        email: 'anis@kine.tn',
        password: 'correctpassword',
      });

      expect(result.accessToken).toBe('mock_token');
      expect(result.user.id).toBe('user_id');
      expect(mockPrismaService.user.update).toHaveBeenCalled();
    });
  });

  describe('refresh', () => {
    it('should return a new access token if verification succeeds', async () => {
      const result = await service.refresh('valid_refresh_token');
      expect(result.accessToken).toBe('mock_token');
      expect(jwt.verify).toHaveBeenCalled();
    });

    it('should throw UnauthorizedException if verification fails', async () => {
      mockJwtService.verify.mockImplementationOnce(() => {
        throw new Error('invalid signature');
      });

      await expect(service.refresh('invalid_refresh_token')).rejects.toThrow(UnauthorizedException);
    });
  });
});
