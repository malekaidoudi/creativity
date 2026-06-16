import { Test, TestingModule } from '@nestjs/testing';
import { NotFoundException, BadRequestException } from '@nestjs/common';
import { PaymentMethod } from '@prisma/client';
import { PaymentsService } from './payments.service';
import { PrismaService } from '../prisma/prisma.service';
import { CreatePaymentDto } from './dto/create-payment.dto';
import { UpdatePaymentDto } from './dto/update-payment.dto';

describe('PaymentsService', () => {
  let service: PaymentsService;

  const mockPrismaService = {
    patient: {
      findFirst: jest.fn(),
    },
    appointment: {
      findFirst: jest.fn(),
    },
    payment: {
      create: jest.fn(),
      findFirst: jest.fn(),
      findUnique: jest.fn(),
      findMany: jest.fn(),
      update: jest.fn(),
      delete: jest.fn(),
    },
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [PaymentsService, { provide: PrismaService, useValue: mockPrismaService }],
    }).compile();

    service = module.get<PaymentsService>(PaymentsService);
    jest.clearAllMocks();
  });

  it('should be defined', () => {
    expect(service).toBeDefined();
  });

  describe('create', () => {
    const cabinetId = 'cab-uuid';
    const patientId = 'patient-uuid';
    const appointmentId = 'appt-uuid';

    const createDto: CreatePaymentDto = {
      patientId,
      amount: 50.5,
      paymentMethod: PaymentMethod.ESPECES,
      isCnam: false,
      notes: 'test note',
    };

    it('should create payment successfully', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.payment.create.mockResolvedValue({ id: 'pay-uuid', ...createDto, cabinetId });

      const result = await service.create(cabinetId, createDto);

      expect(result).toBeDefined();
      expect(mockPrismaService.patient.findFirst).toHaveBeenCalledWith({
        where: { id: patientId, cabinetId },
      });
      expect(mockPrismaService.payment.create).toHaveBeenCalled();
    });

    it('should throw NotFoundException if patient does not exist in cabinet', async () => {
      mockPrismaService.patient.findFirst.mockResolvedValue(null);

      await expect(service.create(cabinetId, createDto)).rejects.toThrow(NotFoundException);
    });

    it('should link appointment and verify matching patient details', async () => {
      const dtoWithAppt = { ...createDto, appointmentId };
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.appointment.findFirst.mockResolvedValue({ id: appointmentId, patientId, cabinetId });
      mockPrismaService.payment.create.mockResolvedValue({ id: 'pay-uuid', ...dtoWithAppt, cabinetId });

      const result = await service.create(cabinetId, dtoWithAppt);

      expect(result).toBeDefined();
      expect(mockPrismaService.appointment.findFirst).toHaveBeenCalledWith({
        where: { id: appointmentId, cabinetId },
      });
    });

    it('should throw NotFoundException if appointment does not exist in cabinet', async () => {
      const dtoWithAppt = { ...createDto, appointmentId };
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.appointment.findFirst.mockResolvedValue(null);

      await expect(service.create(cabinetId, dtoWithAppt)).rejects.toThrow(NotFoundException);
    });

    it('should throw BadRequestException if appointment belongs to a different patient', async () => {
      const dtoWithAppt = { ...createDto, appointmentId };
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: patientId, cabinetId });
      mockPrismaService.appointment.findFirst.mockResolvedValue({
        id: appointmentId,
        patientId: 'other-patient',
        cabinetId,
      });

      await expect(service.create(cabinetId, dtoWithAppt)).rejects.toThrow(BadRequestException);
    });
  });

  describe('findAll', () => {
    const cabinetId = 'cab-uuid';

    it('should return all payments filtered by cabinetId', async () => {
      mockPrismaService.payment.findMany.mockResolvedValue([]);

      const result = await service.findAll(cabinetId, {});

      expect(result).toEqual([]);
      expect(mockPrismaService.payment.findMany).toHaveBeenCalledWith({
        where: { cabinetId },
        orderBy: { paymentDate: 'desc' },
        include: expect.any(Object),
      });
    });

    it('should apply filters for patient, payment method, and dates', async () => {
      mockPrismaService.payment.findMany.mockResolvedValue([]);
      const query = {
        patientId: 'patient-uuid',
        paymentMethod: PaymentMethod.CHEQUE,
        startDate: '2026-06-01T00:00:00.000Z',
        endDate: '2026-06-30T23:59:59.000Z',
      };

      await service.findAll(cabinetId, query);

      expect(mockPrismaService.payment.findMany).toHaveBeenCalledWith({
        where: {
          cabinetId,
          patientId: query.patientId,
          paymentMethod: query.paymentMethod,
          paymentDate: {
            gte: new Date(query.startDate),
            lte: new Date(query.endDate),
          },
        },
        orderBy: { paymentDate: 'desc' },
        include: expect.any(Object),
      });
    });
  });

  describe('findOne', () => {
    const cabinetId = 'cab-uuid';
    const payId = 'pay-uuid';

    it('should return the payment details if found', async () => {
      mockPrismaService.payment.findFirst.mockResolvedValue({ id: payId, cabinetId });

      const result = await service.findOne(cabinetId, payId);

      expect(result).toBeDefined();
      expect(mockPrismaService.payment.findFirst).toHaveBeenCalledWith({
        where: { id: payId, cabinetId },
        include: expect.any(Object),
      });
    });

    it('should throw NotFoundException if payment does not exist', async () => {
      mockPrismaService.payment.findFirst.mockResolvedValue(null);

      await expect(service.findOne(cabinetId, payId)).rejects.toThrow(NotFoundException);
    });
  });

  describe('update', () => {
    const cabinetId = 'cab-uuid';
    const payId = 'pay-uuid';
    const patientId = 'patient-uuid';

    const updateDto: UpdatePaymentDto = {
      amount: 60.0,
      paymentMethod: PaymentMethod.CHEQUE,
    };

    it('should update payment details successfully', async () => {
      mockPrismaService.payment.findFirst.mockResolvedValue({ id: payId, patientId, cabinetId });
      mockPrismaService.payment.update.mockResolvedValue({ id: payId, ...updateDto, cabinetId });

      const result = await service.update(cabinetId, payId, updateDto);

      expect(result).toBeDefined();
      expect(mockPrismaService.payment.update).toHaveBeenCalledWith({
        where: { id: payId },
        data: expect.any(Object),
        include: expect.any(Object),
      });
    });

    it('should throw NotFoundException if payment does not exist', async () => {
      mockPrismaService.payment.findFirst.mockResolvedValue(null);

      await expect(service.update(cabinetId, payId, updateDto)).rejects.toThrow(NotFoundException);
    });

    it('should validate patient replacement match when updated', async () => {
      const newPatientId = 'new-patient-uuid';
      const changePatientDto = { patientId: newPatientId };

      mockPrismaService.payment.findFirst.mockResolvedValue({ id: payId, patientId, cabinetId });
      mockPrismaService.patient.findFirst.mockResolvedValue({ id: newPatientId, cabinetId });
      mockPrismaService.payment.update.mockResolvedValue({ id: payId, patientId: newPatientId, cabinetId });

      await service.update(cabinetId, payId, changePatientDto);

      expect(mockPrismaService.patient.findFirst).toHaveBeenCalledWith({
        where: { id: newPatientId, cabinetId },
      });
    });
  });

  describe('remove', () => {
    const cabinetId = 'cab-uuid';
    const payId = 'pay-uuid';

    it('should delete payment successfully', async () => {
      mockPrismaService.payment.findFirst.mockResolvedValue({ id: payId, cabinetId });
      mockPrismaService.payment.delete.mockResolvedValue({ id: payId });

      const result = await service.remove(cabinetId, payId);

      expect(result).toEqual({ success: true });
      expect(mockPrismaService.payment.delete).toHaveBeenCalledWith({
        where: { id: payId },
      });
    });

    it('should throw NotFoundException if payment not found during remove', async () => {
      mockPrismaService.payment.findFirst.mockResolvedValue(null);

      await expect(service.remove(cabinetId, payId)).rejects.toThrow(NotFoundException);
    });
  });
});
