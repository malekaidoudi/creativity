import { Test, TestingModule } from '@nestjs/testing';
import { NotFoundException } from '@nestjs/common';
import { EvolutionsService } from './evolutions.service';
import { PrismaService } from '../prisma/prisma.service';

describe('EvolutionsService', () => {
  let service: EvolutionsService;

  const mockPrismaService = {
    patient: {
      findFirst: jest.fn(),
    },
    appointment: {
      findFirst: jest.fn(),
    },
    evolution: {
      create: jest.fn(),
      findMany: jest.fn(),
      findFirst: jest.fn(),
      update: jest.fn(),
      delete: jest.fn(),
    },
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [EvolutionsService, { provide: PrismaService, useValue: mockPrismaService }],
    }).compile();

    service = module.get<EvolutionsService>(EvolutionsService);

    jest.clearAllMocks();
  });

  it('should be defined', () => {
    expect(service).toBeDefined();
  });

  describe('create', () => {
    const cabinetId = 'cab-uuid';
    const patientId = 'patient-uuid';
    const practitionerId = 'prac-uuid';
    const createDto = {
      appointmentId: 'appt-uuid',
      objectives: 'Obj 1',
      exercises: 'Ex 1',
      notes: 'Notes 1',
      painLevel: 5,
    };

    it('should create evolution note successfully', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.appointment.findFirst.mockResolvedValue({ id: 'appt-uuid', patientId, cabinetId });
      mockPrismaService.evolution.create.mockResolvedValue({
        id: 'evo-uuid',
        cabinetId,
        patientId,
        practitionerId,
        ...createDto,
        date: new Date(),
      });

      const result = await service.create(cabinetId, patientId, practitionerId, createDto);
      expect(result.id).toBe('evo-uuid');
      expect(result.painLevel).toBe(5);
      expect(mockPrismaService.evolution.create).toHaveBeenCalled();
    });

    it('should throw NotFoundException if patient does not exist', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue(null);

      await expect(service.create(cabinetId, patientId, practitionerId, createDto)).rejects.toThrow(
        new NotFoundException('Patient non trouvé'),
      );
    });

    it('should throw NotFoundException if appointment does not exist', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.appointment.findFirst.mockResolvedValue(null);

      await expect(service.create(cabinetId, patientId, practitionerId, createDto)).rejects.toThrow(
        new NotFoundException('Rendez-vous non trouvé'),
      );
    });
  });

  describe('findAll', () => {
    const cabinetId = 'cab-uuid';
    const patientId = 'patient-uuid';

    it('should return evolution notes list', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.evolution.findMany.mockResolvedValue([
        { id: 'e1', patientId },
        { id: 'e2', patientId },
      ]);

      const result = await service.findAll(cabinetId, patientId);
      expect(result).toHaveLength(2);
      expect(mockPrismaService.evolution.findMany).toHaveBeenCalled();
    });

    it('should throw NotFoundException if patient does not exist', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue(null);

      await expect(service.findAll(cabinetId, patientId)).rejects.toThrow(new NotFoundException('Patient non trouvé'));
    });
  });

  describe('findOne', () => {
    const cabinetId = 'cab-uuid';
    const patientId = 'patient-uuid';

    it('should return note if found', async () => {
      mockPrismaService.evolution.findFirst.mockResolvedValue({ id: 'evo-uuid', patientId, cabinetId });

      const result = await service.findOne(cabinetId, patientId, 'evo-uuid');
      expect(result.id).toBe('evo-uuid');
    });

    it('should throw NotFoundException if note not found', async () => {
      mockPrismaService.evolution.findFirst.mockResolvedValue(null);

      await expect(service.findOne(cabinetId, patientId, 'evo-uuid')).rejects.toThrow(
        new NotFoundException("Note d'évolution non trouvée"),
      );
    });
  });

  describe('update', () => {
    const cabinetId = 'cab-uuid';
    const patientId = 'patient-uuid';
    const updateDto = { objectives: 'Updated Obj' };

    it('should update and return note', async () => {
      mockPrismaService.evolution.findFirst.mockResolvedValue({ id: 'evo-uuid', patientId, cabinetId });
      mockPrismaService.evolution.update.mockResolvedValue({
        id: 'evo-uuid',
        patientId,
        cabinetId,
        objectives: 'Updated Obj',
      });

      const result = await service.update(cabinetId, patientId, 'evo-uuid', updateDto);
      expect(result.objectives).toBe('Updated Obj');
      expect(mockPrismaService.evolution.update).toHaveBeenCalled();
    });

    it('should throw NotFoundException if note not found', async () => {
      mockPrismaService.evolution.findFirst.mockResolvedValue(null);

      await expect(service.update(cabinetId, patientId, 'evo-uuid', updateDto)).rejects.toThrow(
        new NotFoundException("Note d'évolution non trouvée"),
      );
    });
  });

  describe('remove', () => {
    const cabinetId = 'cab-uuid';
    const patientId = 'patient-uuid';

    it('should delete and return success', async () => {
      mockPrismaService.evolution.findFirst.mockResolvedValue({ id: 'evo-uuid', patientId, cabinetId });
      mockPrismaService.evolution.delete.mockResolvedValue({ id: 'evo-uuid' });

      const result = await service.remove(cabinetId, patientId, 'evo-uuid');
      expect(result.success).toBe(true);
      expect(mockPrismaService.evolution.delete).toHaveBeenCalledWith({
        where: { id: 'evo-uuid' },
      });
    });

    it('should throw NotFoundException if note not found', async () => {
      mockPrismaService.evolution.findFirst.mockResolvedValue(null);

      await expect(service.remove(cabinetId, patientId, 'evo-uuid')).rejects.toThrow(
        new NotFoundException("Note d'évolution non trouvée"),
      );
    });
  });
});
