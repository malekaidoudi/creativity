import { Injectable, NotFoundException, BadRequestException } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';
import { CreatePaymentDto } from './dto/create-payment.dto';
import { UpdatePaymentDto } from './dto/update-payment.dto';
import { QueryPaymentDto } from './dto/query-payment.dto';

@Injectable()
export class PaymentsService {
  constructor(private readonly prisma: PrismaService) {}

  async create(cabinetId: string, dto: CreatePaymentDto) {
    // 1. Verify patient exists in active cabinet
    const patient = await this.prisma.patient.findFirst({
      where: { id: dto.patientId, cabinetId },
    });
    if (!patient) {
      throw new NotFoundException('Patient non trouvé');
    }

    // 2. If appointmentId is provided, verify it belongs to this patient and cabinet
    if (dto.appointmentId) {
      const appointment = await this.prisma.appointment.findFirst({
        where: { id: dto.appointmentId, cabinetId },
      });
      if (!appointment) {
        throw new NotFoundException('Rendez-vous non trouvé');
      }
      if (appointment.patientId !== dto.patientId) {
        throw new BadRequestException('Le rendez-vous ne correspond pas au patient sélectionné.');
      }
    }

    // 3. Create payment entry
    return this.prisma.payment.create({
      data: {
        cabinetId,
        patientId: dto.patientId,
        appointmentId: dto.appointmentId || null,
        amount: dto.amount,
        paymentMethod: dto.paymentMethod,
        isCnam: dto.isCnam ?? false,
        cnamReference: dto.cnamReference || null,
        notes: dto.notes || null,
        paymentDate: dto.paymentDate ? new Date(dto.paymentDate) : new Date(),
      },
      include: {
        patient: {
          select: {
            id: true,
            firstName: true,
            lastName: true,
            phone: true,
          },
        },
        appointment: {
          select: {
            id: true,
            startTime: true,
            endTime: true,
            sessionType: true,
          },
        },
      },
    });
  }

  async findAll(cabinetId: string, query: QueryPaymentDto) {
    const { patientId, startDate, endDate, paymentMethod } = query;
    const where: any = { cabinetId };

    if (patientId) {
      where.patientId = patientId;
    }
    if (paymentMethod) {
      where.paymentMethod = paymentMethod;
    }
    if (startDate || endDate) {
      where.paymentDate = {};
      if (startDate) {
        where.paymentDate.gte = new Date(startDate);
      }
      if (endDate) {
        where.paymentDate.lte = new Date(endDate);
      }
    }

    return this.prisma.payment.findMany({
      where,
      orderBy: { paymentDate: 'desc' },
      include: {
        patient: {
          select: {
            id: true,
            firstName: true,
            lastName: true,
            phone: true,
          },
        },
        appointment: {
          select: {
            id: true,
            startTime: true,
            endTime: true,
            sessionType: true,
          },
        },
      },
    });
  }

  async findOne(cabinetId: string, id: string) {
    const payment = await this.prisma.payment.findFirst({
      where: { id, cabinetId },
      include: {
        patient: {
          select: {
            id: true,
            firstName: true,
            lastName: true,
            phone: true,
          },
        },
        appointment: {
          select: {
            id: true,
            startTime: true,
            endTime: true,
            sessionType: true,
          },
        },
      },
    });

    if (!payment) {
      throw new NotFoundException('Paiement non trouvé');
    }

    return payment;
  }

  async update(cabinetId: string, id: string, dto: UpdatePaymentDto) {
    const existing = await this.prisma.payment.findFirst({
      where: { id, cabinetId },
    });
    if (!existing) {
      throw new NotFoundException('Paiement non trouvé');
    }

    let finalPatientId = existing.patientId;

    // 1. If updating patient, verify patient exists in the cabinet
    if (dto.patientId) {
      const patient = await this.prisma.patient.findFirst({
        where: { id: dto.patientId, cabinetId },
      });
      if (!patient) {
        throw new NotFoundException('Patient non trouvé');
      }
      finalPatientId = dto.patientId;
    }

    // 2. If appointmentId is updated, check target details
    if (dto.appointmentId !== undefined) {
      if (dto.appointmentId) {
        const appt = await this.prisma.appointment.findFirst({
          where: { id: dto.appointmentId, cabinetId },
        });
        if (!appt) {
          throw new NotFoundException('Rendez-vous non trouvé');
        }
        if (appt.patientId !== finalPatientId) {
          throw new BadRequestException('Le rendez-vous ne correspond pas au patient sélectionné.');
        }
      }
    } else if (dto.patientId && existing.appointmentId) {
      // Patient is changing but appointmentId is not updated in the request payload
      // Verify existing appointment matches the new patient
      const appt = await this.prisma.appointment.findFirst({
        where: { id: existing.appointmentId, cabinetId },
      });
      if (appt && appt.patientId !== finalPatientId) {
        throw new BadRequestException('Le rendez-vous existant ne correspond pas au nouveau patient sélectionné.');
      }
    }

    return this.prisma.payment.update({
      where: { id },
      data: {
        patientId: dto.patientId,
        appointmentId: dto.appointmentId === null ? null : dto.appointmentId,
        amount: dto.amount,
        paymentMethod: dto.paymentMethod,
        isCnam: dto.isCnam,
        cnamReference: dto.cnamReference,
        notes: dto.notes,
        paymentDate: dto.paymentDate ? new Date(dto.paymentDate) : undefined,
      },
      include: {
        patient: {
          select: {
            id: true,
            firstName: true,
            lastName: true,
            phone: true,
          },
        },
        appointment: {
          select: {
            id: true,
            startTime: true,
            endTime: true,
            sessionType: true,
          },
        },
      },
    });
  }

  async remove(cabinetId: string, id: string) {
    const existing = await this.prisma.payment.findFirst({
      where: { id, cabinetId },
    });
    if (!existing) {
      throw new NotFoundException('Paiement non trouvé');
    }

    await this.prisma.payment.delete({
      where: { id },
    });

    return { success: true };
  }
}
