import { Test, TestingModule } from '@nestjs/testing';
import { NotFoundException, BadRequestException } from '@nestjs/common';
import { AppointmentStatus } from '@prisma/client';
import { AppointmentsService } from './appointments.service';
import { PrismaService } from '../prisma/prisma.service';
import { CreateAppointmentDto, RecurrenceFrequency } from './dto/create-appointment.dto';

describe('AppointmentsService', () => {
  let service: AppointmentsService;

  const mockPrismaService = {
    patient: {
      findFirst: jest.fn(),
    },
    user: {
      findFirst: jest.fn(),
    },
    cabinet: {
      findUnique: jest.fn(),
    },
    appointment: {
      create: jest.fn(),
      findFirst: jest.fn(),
      findUnique: jest.fn(),
      findMany: jest.fn(),
      update: jest.fn(),
      delete: jest.fn(),
      deleteMany: jest.fn(),
    },
    $transaction: jest.fn().mockImplementation((arg) => {
      if (typeof arg === 'function') {
        return arg(mockPrismaService);
      }
      return Promise.all(arg);
    }),
  };

  const cabinetMock = {
    id: 'cab-uuid',
    name: 'Cabinet Test',
    openingHours: {
      monday: '08:30-18:30',
      tuesday: '08:30-18:30',
      wednesday: '08:30-18:30',
      thursday: '08:30-18:30',
      friday: '08:30-18:30',
      saturday: 'closed',
      sunday: 'closed',
    },
    sessionTypes: [
      { name: 'Kiné générale', duration: 30, price: 40 },
      { name: 'Séance longue', duration: 60, price: 70 },
    ],
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [AppointmentsService, { provide: PrismaService, useValue: mockPrismaService }],
    }).compile();

    service = module.get<AppointmentsService>(AppointmentsService);

    jest.clearAllMocks();
  });

  it('should be defined', () => {
    expect(service).toBeDefined();
  });

  describe('create', () => {
    const cabinetId = 'cab-uuid';
    const patientId = 'patient-uuid';
    const practitionerId = 'prac-uuid';

    // Monday, June 15, 2026 (9:00 UTC = 10:00 Tunis)
    const validStartTime = '2026-06-15T09:00:00.000Z';
    const validEndTime = '2026-06-15T09:45:00.000Z';

    const createDto: CreateAppointmentDto = {
      patientId,
      practitionerId,
      startTime: validStartTime,
      endTime: validEndTime,
      sessionType: 'Kiné générale',
      notes: 'Test notes',
    };

    it('should create single appointment successfully', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.user.findFirst.mockResolvedValue({ id: practitionerId, cabinetId });
      mockPrismaService.cabinet.findUnique.mockResolvedValue(cabinetMock);
      mockPrismaService.appointment.findFirst.mockResolvedValue(null);
      mockPrismaService.appointment.create.mockResolvedValue({
        id: 'appt-1',
        cabinetId,
        patientId,
        practitionerId,
        startTime: new Date(validStartTime),
        endTime: new Date(validEndTime),
        sessionType: 'Kiné générale',
        status: AppointmentStatus.SCHEDULED,
        notes: 'Test notes',
      });

      const result = await service.create(cabinetId, createDto);

      expect(result.success).toBe(true);
      expect(result.count).toBe(1);
      expect(result.data[0].id).toBe('appt-1');
      expect(mockPrismaService.appointment.create).toHaveBeenCalled();
    });

    it('should throw NotFoundException if patient does not exist in cabinet', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue(null);

      await expect(service.create(cabinetId, createDto)).rejects.toThrow(new NotFoundException('Patient non trouvé'));
    });

    it('should throw NotFoundException if practitioner does not exist in cabinet', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.user.findFirst.mockResolvedValue(null);

      await expect(service.create(cabinetId, createDto)).rejects.toThrow(new NotFoundException('Praticien non trouvé'));
    });

    it('should throw BadRequestException if session type is not configured', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.user.findFirst.mockResolvedValue({ id: practitionerId, cabinetId });
      mockPrismaService.cabinet.findUnique.mockResolvedValue(cabinetMock);

      const invalidSessionTypeDto = { ...createDto, sessionType: 'Session Inconnue' };

      await expect(service.create(cabinetId, invalidSessionTypeDto)).rejects.toThrow(
        new BadRequestException("Le type de séance sélectionné n'est pas configuré pour ce cabinet."),
      );
    });

    it('should throw BadRequestException if end time is before start time', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.user.findFirst.mockResolvedValue({ id: practitionerId, cabinetId });
      mockPrismaService.cabinet.findUnique.mockResolvedValue(cabinetMock);

      const invalidTimeDto = {
        ...createDto,
        startTime: '2026-06-15T10:00:00.000Z',
        endTime: '2026-06-15T09:00:00.000Z',
      };

      await expect(service.create(cabinetId, invalidTimeDto)).rejects.toThrow(
        new BadRequestException("L'heure de début doit être antérieure à l'heure de fin."),
      );
    });

    it('should throw BadRequestException if appointment day is closed', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.user.findFirst.mockResolvedValue({ id: practitionerId, cabinetId });
      mockPrismaService.cabinet.findUnique.mockResolvedValue(cabinetMock);

      // Sunday, June 14, 2026
      const closedDayDto = {
        ...createDto,
        startTime: '2026-06-14T09:00:00.000Z',
        endTime: '2026-06-14T09:45:00.000Z',
      };

      await expect(service.create(cabinetId, closedDayDto)).rejects.toThrow(
        new BadRequestException('Le cabinet est fermé le jour sélectionné.'),
      );
    });

    it('should throw BadRequestException if appointment hours are outside cabinet opening hours', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.user.findFirst.mockResolvedValue({ id: practitionerId, cabinetId });
      mockPrismaService.cabinet.findUnique.mockResolvedValue(cabinetMock);

      // monday local Tunis is 08:30-18:30.
      // 06:00 UTC = 07:00 Tunis (closed)
      const earlyDto = {
        ...createDto,
        startTime: '2026-06-15T06:00:00.000Z',
        endTime: '2026-06-15T06:45:00.000Z',
      };

      await expect(service.create(cabinetId, earlyDto)).rejects.toThrow(
        new BadRequestException("Le rendez-vous doit s'inscrire dans les horaires d'ouverture du cabinet."),
      );
    });

    it('should throw BadRequestException if there is a practitioner conflict', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.user.findFirst.mockResolvedValue({ id: practitionerId, cabinetId });
      mockPrismaService.cabinet.findUnique.mockResolvedValue(cabinetMock);
      mockPrismaService.appointment.findFirst.mockResolvedValue({ id: 'existing-appt' });

      await expect(service.create(cabinetId, createDto)).rejects.toThrow(
        new BadRequestException("Conflit d'horaire : le praticien est déjà réservé sur ce créneau."),
      );
    });

    it('should support recurring weekly appointments in a transaction', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.user.findFirst.mockResolvedValue({ id: practitionerId, cabinetId });
      mockPrismaService.cabinet.findUnique.mockResolvedValue(cabinetMock);
      mockPrismaService.appointment.findFirst.mockResolvedValue(null);

      mockPrismaService.appointment.create.mockImplementation((args) => Promise.resolve(args.data));

      const recurringDto: CreateAppointmentDto = {
        ...createDto,
        recurrenceFrequency: RecurrenceFrequency.WEEKLY,
        recurrenceCount: 3,
      };

      const result = await service.create(cabinetId, recurringDto);

      expect(result.success).toBe(true);
      expect(result.count).toBe(3);
      expect(result.data).toHaveLength(3);
      expect(result.data[0].recurrenceGroupId).toBeDefined();
      expect(result.data[0].recurrenceGroupId).toBe(result.data[1].recurrenceGroupId);

      // Verify they are one week apart
      const t1 = new Date(result.data[0].startTime).getTime();
      const t2 = new Date(result.data[1].startTime).getTime();
      const oneWeekMs = 7 * 24 * 60 * 60 * 1000;
      expect(t2 - t1).toBe(oneWeekMs);

      expect(mockPrismaService.$transaction).toHaveBeenCalled();
    });
  });

  describe('findAll', () => {
    const cabinetId = 'cab-uuid';

    it('should return all appointments in the cabinet, matching filters', async () => {
      const mockList = [
        { id: 'a1', startTime: new Date('2026-06-15T09:00:00Z') },
        { id: 'a2', startTime: new Date('2026-06-15T10:00:00Z') },
      ];
      mockPrismaService.appointment.findMany.mockResolvedValue(mockList);

      const result = await service.findAll(cabinetId, {
        patientId: 'patient-1',
        practitionerId: 'prac-1',
        startDate: '2026-06-15T00:00:00Z',
        endDate: '2026-06-15T23:59:59Z',
      });

      expect(result).toEqual(mockList);
      expect(mockPrismaService.appointment.findMany).toHaveBeenCalledWith({
        where: {
          cabinetId,
          patientId: 'patient-1',
          practitionerId: 'prac-1',
          startTime: {
            gte: new Date('2026-06-15T00:00:00Z'),
            lte: new Date('2026-06-15T23:59:59Z'),
          },
        },
        orderBy: { startTime: 'asc' },
        include: {
          patient: {
            select: { id: true, firstName: true, lastName: true, phone: true, email: true },
          },
          practitioner: {
            select: { id: true, firstName: true, lastName: true },
          },
        },
      });
    });
  });

  describe('findOne', () => {
    const cabinetId = 'cab-uuid';

    it('should return single appointment if found', async () => {
      const mockAppt = { id: 'appt-1', cabinetId };
      mockPrismaService.appointment.findFirst.mockResolvedValue(mockAppt);

      const result = await service.findOne(cabinetId, 'appt-1');
      expect(result).toEqual(mockAppt);
    });

    it('should throw NotFoundException if not found', async () => {
      mockPrismaService.appointment.findFirst.mockResolvedValue(null);

      await expect(service.findOne(cabinetId, 'missing-1')).rejects.toThrow(
        new NotFoundException('Rendez-vous non trouvé'),
      );
    });
  });

  describe('update', () => {
    const cabinetId = 'cab-uuid';
    const id = 'appt-1';
    const existingAppt = {
      id,
      cabinetId,
      practitionerId: 'prac-uuid',
      startTime: new Date('2026-06-15T09:00:00.000Z'),
      endTime: new Date('2026-06-15T09:45:00.000Z'),
      sessionType: 'Kiné générale',
    };

    it('should update appointment details successfully', async () => {
      mockPrismaService.appointment.findFirst.mockResolvedValue(existingAppt);
      mockPrismaService.cabinet.findUnique.mockResolvedValue(cabinetMock);
      mockPrismaService.appointment.update.mockResolvedValue({
        ...existingAppt,
        notes: 'Updated notes',
      });

      const result = await service.update(cabinetId, id, { notes: 'Updated notes' });
      expect(result.notes).toBe('Updated notes');
      expect(mockPrismaService.appointment.update).toHaveBeenCalled();
    });

    it('should check conflicts excluding current appointment during timeshift', async () => {
      mockPrismaService.appointment.findFirst.mockResolvedValueOnce(existingAppt).mockResolvedValueOnce(null);
      mockPrismaService.cabinet.findUnique.mockResolvedValue(cabinetMock);
      await service.update(cabinetId, id, {
        startTime: '2026-06-15T10:00:00.000Z',
        endTime: '2026-06-15T10:45:00.000Z',
      });

      expect(mockPrismaService.appointment.findFirst).toHaveBeenCalledWith({
        where: expect.objectContaining({
          id: { not: id },
        }),
      });
    });

    it('should update all future occurrences when changeSeries is true', async () => {
      const seriesAppts = [
        {
          ...existingAppt,
          id: 'a-1',
          startTime: new Date('2026-06-15T09:00:00Z'),
          endTime: new Date('2026-06-15T09:45:00Z'),
          recurrenceGroupId: 'g-1',
        },
        {
          ...existingAppt,
          id: 'a-2',
          startTime: new Date('2026-06-22T09:00:00Z'),
          endTime: new Date('2026-06-22T09:45:00Z'),
          recurrenceGroupId: 'g-1',
        },
      ];
      mockPrismaService.appointment.findFirst.mockResolvedValueOnce(seriesAppts[0]).mockResolvedValue(null);
      mockPrismaService.appointment.findMany.mockResolvedValue(seriesAppts);
      mockPrismaService.cabinet.findUnique.mockResolvedValue(cabinetMock);
      mockPrismaService.appointment.findUnique.mockResolvedValue(seriesAppts[0]);
      mockPrismaService.appointment.update.mockImplementation((args) =>
        Promise.resolve({ id: args.where.id, ...args.data }),
      );

      await service.update(
        cabinetId,
        'a-1',
        {
          startTime: '2026-06-15T10:00:00.000Z',
          endTime: '2026-06-15T10:45:00.000Z',
        },
        true,
      );

      expect(mockPrismaService.$transaction).toHaveBeenCalled();
    });
  });

  describe('remove', () => {
    const cabinetId = 'cab-uuid';
    const id = 'appt-1';

    it('should delete appointment successfully', async () => {
      mockPrismaService.appointment.findFirst.mockResolvedValue({ id, cabinetId });
      mockPrismaService.appointment.delete.mockResolvedValue({ id });

      const result = await service.remove(cabinetId, id);
      expect(result.success).toBe(true);
      expect(mockPrismaService.appointment.delete).toHaveBeenCalledWith({ where: { id } });
    });

    it('should throw NotFoundException if not found', async () => {
      mockPrismaService.appointment.findFirst.mockResolvedValue(null);

      await expect(service.remove(cabinetId, id)).rejects.toThrow(new NotFoundException('Rendez-vous non trouvé'));
    });

    it('should delete all future occurrences when changeSeries is true', async () => {
      mockPrismaService.appointment.findFirst.mockResolvedValue({
        id,
        cabinetId,
        recurrenceGroupId: 'g-1',
        startTime: new Date(),
      });
      mockPrismaService.appointment.deleteMany.mockResolvedValue({ count: 2 });

      const result = await service.remove(cabinetId, id, true);
      expect(result.success).toBe(true);
      expect(mockPrismaService.appointment.deleteMany).toHaveBeenCalledWith({
        where: {
          cabinetId,
          recurrenceGroupId: 'g-1',
          startTime: { gte: expect.any(Date) },
        },
      });
    });
  });
});
