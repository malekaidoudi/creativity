import { Test, TestingModule } from '@nestjs/testing';
import { BadRequestException, NotFoundException } from '@nestjs/common';
import { UsersService } from './users.service';
import { PrismaService } from '../prisma/prisma.service';
import { Role } from '@prisma/client';

describe('UsersService', () => {
  let service: UsersService;

  const mockPrismaService = {
    user: {
      findMany: jest.fn(),
      findFirst: jest.fn(),
      findUnique: jest.fn(),
      create: jest.fn(),
      update: jest.fn(),
      count: jest.fn(),
    },
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [UsersService, { provide: PrismaService, useValue: mockPrismaService }],
    }).compile();

    service = module.get<UsersService>(UsersService);

    jest.clearAllMocks();
  });

  it('should be defined', () => {
    expect(service).toBeDefined();
  });

  describe('findAll', () => {
    it('should return a list of sanitized users', async () => {
      mockPrismaService.user.findMany.mockResolvedValue([
        {
          id: '1',
          email: 'test1@kine.tn',
          firstName: 'A',
          lastName: 'B',
          role: 'PRATICIEN',
          isActive: true,
          cabinetId: 'cab_id',
        },
      ]);

      const result = await service.findAll('cab_id');
      expect(result).toHaveLength(1);
      expect(result[0].email).toBe('test1@kine.tn');
      expect(result[0]).not.toHaveProperty('passwordHash');
    });
  });

  describe('create', () => {
    it('should throw BadRequestException if email already exists', async () => {
      mockPrismaService.user.findUnique.mockResolvedValue({ id: 'existing' });

      await expect(
        service.create('cab_id', {
          email: 'test@kine.tn',
          password: 'Password123!',
          firstName: 'Anis',
          lastName: 'Ben Youssef',
          role: Role.PRATICIEN,
        }),
      ).rejects.toThrow(BadRequestException);
    });

    it('should create and return sanitized user', async () => {
      mockPrismaService.user.findUnique.mockResolvedValue(null);
      mockPrismaService.user.create.mockResolvedValue({
        id: 'new_uuid',
        email: 'test@kine.tn',
        passwordHash: 'hashed',
        firstName: 'Anis',
        lastName: 'Ben Youssef',
        role: Role.PRATICIEN,
        isActive: true,
        cabinetId: 'cab_id',
      });

      const result = await service.create('cab_id', {
        email: 'test@kine.tn',
        password: 'Password123!',
        firstName: 'Anis',
        lastName: 'Ben Youssef',
        role: Role.PRATICIEN,
      });

      expect(result.id).toBe('new_uuid');
      expect(result.email).toBe('test@kine.tn');
    });
  });

  describe('deactivate', () => {
    it('should throw NotFoundException if user not found', async () => {
      mockPrismaService.user.findFirst.mockResolvedValue(null);

      await expect(service.deactivate('cab_id', 'user_id', 'curr_id')).rejects.toThrow(NotFoundException);
    });

    it('should throw BadRequestException if trying to deactivate self', async () => {
      mockPrismaService.user.findFirst.mockResolvedValue({
        id: 'user_id',
        role: Role.PRATICIEN,
        isActive: true,
      });

      await expect(service.deactivate('cab_id', 'user_id', 'user_id')).rejects.toThrow(
        new BadRequestException('Vous ne pouvez pas désactiver votre propre compte'),
      );
    });

    it('should throw BadRequestException if trying to deactivate the last active practitioner', async () => {
      mockPrismaService.user.findFirst.mockResolvedValue({
        id: 'user_id',
        role: Role.PRATICIEN,
        isActive: true,
      });
      mockPrismaService.user.count.mockResolvedValue(1);

      await expect(service.deactivate('cab_id', 'user_id', 'other_id')).rejects.toThrow(
        new BadRequestException('Le cabinet doit conserver au moins un praticien actif'),
      );
    });

    it('should deactivate user successfully if safeguards pass', async () => {
      mockPrismaService.user.findFirst.mockResolvedValue({
        id: 'user_id',
        role: Role.SECRETAIRE,
        isActive: true,
      });
      mockPrismaService.user.update.mockResolvedValue({
        id: 'user_id',
        role: Role.SECRETAIRE,
        isActive: false,
      });

      const result = await service.deactivate('cab_id', 'user_id', 'practitioner_id');
      expect(result.isActive).toBe(false);
      expect(mockPrismaService.user.update).toHaveBeenCalledWith({
        where: { id: 'user_id' },
        data: { isActive: false },
      });
    });
  });
});
