import { Test, TestingModule } from '@nestjs/testing';
import { NotFoundException, ForbiddenException } from '@nestjs/common';
import { Role } from '@prisma/client';
import { PatientsService } from './patients.service';
import { PrismaService } from '../prisma/prisma.service';

describe('PatientsService', () => {
  let service: PatientsService;

  const mockPrismaService = {
    patient: {
      create: jest.fn(),
      findFirst: jest.fn(),
      findMany: jest.fn(),
      count: jest.fn(),
      update: jest.fn(),
      delete: jest.fn(),
    },
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [PatientsService, { provide: PrismaService, useValue: mockPrismaService }],
    }).compile();

    service = module.get<PatientsService>(PatientsService);

    jest.clearAllMocks();
  });

  it('should be defined', () => {
    expect(service).toBeDefined();
  });

  describe('create', () => {
    const cabinetId = 'cabinet-uuid';
    const createDto = {
      firstName: 'Salim',
      lastName: 'Trabelsi',
      email: 'salim@email.tn',
      phone: '216999999',
      birthDate: '1985-06-12',
      anamnesis: 'Mal de dos chronique',
      initialEvaluation: { painScale: 6 },
    };

    it('should create patient with medical data for PRATICIEN role', async () => {
      const mockPatient = {
        id: 'patient-uuid',
        cabinetId,
        ...createDto,
        birthDate: new Date(createDto.birthDate),
        cnamCeiling: null,
      };
      mockPrismaService.patient.create.mockResolvedValue(mockPatient);

      const result = await service.create(cabinetId, createDto, Role.PRATICIEN);
      expect(result).toEqual({
        ...mockPatient,
        cnamCeiling: null,
      });
      expect(mockPrismaService.patient.create).toHaveBeenCalled();
    });

    it('should throw ForbiddenException for SECRETAIRE role if medical data is provided', async () => {
      await expect(service.create(cabinetId, createDto, Role.SECRETAIRE)).rejects.toThrow(ForbiddenException);
      expect(mockPrismaService.patient.create).not.toHaveBeenCalled();
    });

    it('should create patient without medical data for SECRETAIRE role', async () => {
      const createDtoNoMedical = {
        firstName: 'Salim',
        lastName: 'Trabelsi',
        email: 'salim@email.tn',
        phone: '216999999',
        birthDate: '1985-06-12',
      };
      const mockPatient = {
        id: 'patient-uuid',
        cabinetId,
        ...createDtoNoMedical,
        birthDate: new Date(createDtoNoMedical.birthDate),
        anamnesis: null,
        initialEvaluation: null,
        cnamCeiling: null,
      };
      mockPrismaService.patient.create.mockResolvedValue(mockPatient);

      const result = await service.create(cabinetId, createDtoNoMedical, Role.SECRETAIRE);
      expect(result).toEqual({
        id: 'patient-uuid',
        cabinetId,
        ...createDtoNoMedical,
        birthDate: new Date(createDtoNoMedical.birthDate),
        cnamCeiling: null,
      });
      expect(result.anamnesis).toBeUndefined();
      expect(result.initialEvaluation).toBeUndefined();
    });
  });

  describe('findAll', () => {
    const cabinetId = 'cabinet-uuid';
    const mockPatients = [
      {
        id: 'p1',
        cabinetId,
        firstName: 'Ali',
        lastName: 'Ben Amor',
        anamnesis: 'Fracture',
        initialEvaluation: { pain: 8 },
        cnamCeiling: 120.5,
      },
      {
        id: 'p2',
        cabinetId,
        firstName: 'Bassem',
        lastName: 'Zarrouk',
        anamnesis: null,
        initialEvaluation: null,
        cnamCeiling: null,
      },
    ];

    it('should list patients with medical data for PRATICIEN role', async () => {
      mockPrismaService.patient.count.mockResolvedValue(2);
      mockPrismaService.patient.findMany.mockResolvedValue(mockPatients);

      const result = await service.findAll(cabinetId, { page: 1, limit: 10 }, Role.PRATICIEN);
      expect(result.success).toBe(true);
      expect(result.data).toHaveLength(2);
      expect(result.data[0].anamnesis).toBe('Fracture');
      expect(result.data[0].cnamCeiling).toBe(120.5);
      expect(result.meta.total).toBe(2);
    });

    it('should strip medical data for SECRETAIRE role', async () => {
      mockPrismaService.patient.count.mockResolvedValue(2);
      mockPrismaService.patient.findMany.mockResolvedValue(mockPatients);

      const result = await service.findAll(cabinetId, { page: 1, limit: 10 }, Role.SECRETAIRE);
      expect(result.data).toHaveLength(2);
      expect(result.data[0].anamnesis).toBeUndefined();
      expect(result.data[0].initialEvaluation).toBeUndefined();
      expect(result.data[0].cnamCeiling).toBe(120.5);
    });
  });

  describe('findOne', () => {
    const cabinetId = 'cabinet-uuid';
    const mockPatient = {
      id: 'patient-uuid',
      cabinetId,
      firstName: 'Hedi',
      lastName: 'Jouini',
      anamnesis: 'Trouble équilibre',
      initialEvaluation: { score: 12 },
    };

    it('should return patient for PRATICIEN', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue(mockPatient);

      const result = await service.findOne(cabinetId, 'patient-uuid', Role.PRATICIEN);
      expect(result).toEqual(mockPatient);
    });

    it('should strip medical data for SECRETAIRE', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue(mockPatient);

      const result = await service.findOne(cabinetId, 'patient-uuid', Role.SECRETAIRE);
      expect(result.firstName).toBe('Hedi');
      expect(result.anamnesis).toBeUndefined();
      expect(result.initialEvaluation).toBeUndefined();
    });

    it('should throw NotFoundException if patient does not exist', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue(null);

      await expect(service.findOne(cabinetId, 'missing-uuid', Role.PRATICIEN)).rejects.toThrow(NotFoundException);
    });
  });

  describe('update', () => {
    const cabinetId = 'cabinet-uuid';
    const existingPatient = {
      id: 'p1',
      cabinetId,
      firstName: 'Karim',
      lastName: 'Saidi',
      anamnesis: 'Old medical details',
    };

    it('should update patient and medical data for PRATICIEN', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue(existingPatient);
      mockPrismaService.patient.update.mockResolvedValue({
        ...existingPatient,
        firstName: 'Karim Updated',
        anamnesis: 'New medical details',
      });

      const result = await service.update(
        cabinetId,
        'p1',
        { firstName: 'Karim Updated', anamnesis: 'New medical details' },
        Role.PRATICIEN,
      );
      expect(result.firstName).toBe('Karim Updated');
      expect(result.anamnesis).toBe('New medical details');
    });

    it('should throw ForbiddenException if SECRETAIRE attempts to update medical data', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue(existingPatient);

      await expect(
        service.update(cabinetId, 'p1', { anamnesis: 'Illegal update by secretary' }, Role.SECRETAIRE),
      ).rejects.toThrow(ForbiddenException);
    });

    it('should allow SECRETAIRE to update non-medical data', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue(existingPatient);
      mockPrismaService.patient.update.mockResolvedValue({
        ...existingPatient,
        phone: '12345678',
      });

      const result = await service.update(cabinetId, 'p1', { phone: '12345678' }, Role.SECRETAIRE);
      expect(result.phone).toBe('12345678');
      expect(result.anamnesis).toBeUndefined();
    });
  });

  describe('remove', () => {
    const cabinetId = 'cabinet-uuid';
    const existingPatient = { id: 'p1', cabinetId };

    it('should remove patient successfully', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue(existingPatient);
      mockPrismaService.patient.delete.mockResolvedValue(existingPatient);

      const result = await service.remove(cabinetId, 'p1');
      expect(result.success).toBe(true);
      expect(mockPrismaService.patient.delete).toHaveBeenCalledWith({
        where: { id: 'p1' },
      });
    });

    it('should throw NotFoundException if patient does not exist', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue(null);

      await expect(service.remove(cabinetId, 'p2')).rejects.toThrow(NotFoundException);
    });
  });
});
