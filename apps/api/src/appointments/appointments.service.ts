import { Injectable, NotFoundException, BadRequestException } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';
import { CreateAppointmentDto, RecurrenceFrequency } from './dto/create-appointment.dto';
import { UpdateAppointmentDto } from './dto/update-appointment.dto';
import { QueryAppointmentDto } from './dto/query-appointment.dto';
import { AppointmentStatus } from '@prisma/client';
import { randomUUID } from 'crypto';

@Injectable()
export class AppointmentsService {
  constructor(private readonly prisma: PrismaService) {}

  // Helper: check Tunis time in minutes from midnight
  private getTunisTimeInMinutes(d: Date): number {
    const parts = new Intl.DateTimeFormat('en-US', {
      timeZone: 'Africa/Tunis',
      hour: '2-digit',
      minute: '2-digit',
      hourCycle: 'h23',
    }).formatToParts(d);
    const hour = parseInt(parts.find((p) => p.type === 'hour')?.value || '0', 10);
    const minute = parseInt(parts.find((p) => p.type === 'minute')?.value || '0', 10);
    return hour * 60 + minute;
  }

  // Helper: validate operating hours
  private async validateOperatingHours(cabinetId: string, start: Date, end: Date) {
    const cabinet = await this.prisma.cabinet.findUnique({
      where: { id: cabinetId },
    });
    if (!cabinet) {
      throw new NotFoundException('Cabinet non trouvé');
    }

    const days = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];
    const dayOfWeek = days[start.getDay()];
    const hoursConfig = (cabinet.openingHours as Record<string, string>) || {};
    const range = hoursConfig[dayOfWeek];

    if (!range || range.toLowerCase() === 'closed') {
      throw new BadRequestException('Le cabinet est fermé le jour sélectionné.');
    }

    const [openStr, closeStr] = range.split('-');
    const [openH, openM] = openStr.split(':').map(Number);
    const [closeH, closeM] = closeStr.split(':').map(Number);
    const openTime = openH * 60 + openM;
    const closeTime = closeH * 60 + closeM;

    const startTime = this.getTunisTimeInMinutes(start);
    const endTime = this.getTunisTimeInMinutes(end);

    if (startTime < openTime || endTime > closeTime || startTime >= endTime) {
      throw new BadRequestException("Le rendez-vous doit s'inscrire dans les horaires d'ouverture du cabinet.");
    }
  }

  // Helper: validate session type is configured in cabinet
  private async validateSessionType(cabinetId: string, sessionType: string) {
    const cabinet = await this.prisma.cabinet.findUnique({
      where: { id: cabinetId },
    });
    if (!cabinet) {
      throw new NotFoundException('Cabinet non trouvé');
    }

    const sessionTypes = (cabinet.sessionTypes as Array<{ name: string; duration: number; price: number }>) || [];
    const isValid = sessionTypes.some((s) => s.name === sessionType);
    if (!isValid) {
      throw new BadRequestException("Le type de séance sélectionné n'est pas configuré pour ce cabinet.");
    }
  }

  // Helper: validate overlap conflicts for practitioner
  private async checkConflict(cabinetId: string, practitionerId: string, start: Date, end: Date, excludeId?: string) {
    const conflict = await this.prisma.appointment.findFirst({
      where: {
        cabinetId,
        practitionerId,
        id: excludeId ? { not: excludeId } : undefined,
        status: { not: AppointmentStatus.CANCELLED },
        OR: [
          {
            startTime: { lt: end },
            endTime: { gt: start },
          },
        ],
      },
    });

    if (conflict) {
      throw new BadRequestException("Conflit d'horaire : le praticien est déjà réservé sur ce créneau.");
    }
  }

  private async checkConflictExcludingSeries(
    cabinetId: string,
    practitionerId: string,
    start: Date,
    end: Date,
    excludeIds: string[],
  ) {
    const conflict = await this.prisma.appointment.findFirst({
      where: {
        cabinetId,
        practitionerId,
        id: { notIn: excludeIds },
        status: { not: AppointmentStatus.CANCELLED },
        OR: [
          {
            startTime: { lt: end },
            endTime: { gt: start },
          },
        ],
      },
    });

    if (conflict) {
      throw new BadRequestException("Conflit d'horaire : le praticien est déjà réservé sur ce créneau.");
    }
  }

  // Helper: generate recurring slot list
  private getRecurrenceDates(
    baseStart: Date,
    baseEnd: Date,
    count: number,
    daysOfWeek?: string[],
  ): Array<{ start: Date; end: Date }> {
    const occurrences: Array<{ start: Date; end: Date }> = [];
    const daysMapping: Record<string, number> = {
      sunday: 0,
      monday: 1,
      tuesday: 2,
      wednesday: 3,
      thursday: 4,
      friday: 5,
      saturday: 6,
    };

    const targetDays =
      daysOfWeek && daysOfWeek.length > 0
        ? daysOfWeek.map((d) => daysMapping[d.toLowerCase()]).filter((d) => d !== undefined)
        : [baseStart.getDay()];

    const baseStartDay = baseStart.getDay();

    for (let w = 0; w < count; w++) {
      for (const targetDay of targetDays) {
        const dayDiff = targetDay - baseStartDay;
        const offsetDays = dayDiff + w * 7;

        if (w === 0 && dayDiff < 0) {
          continue; // skip days in the past during week 0
        }

        const start = new Date(baseStart);
        start.setDate(start.getDate() + offsetDays);

        const end = new Date(baseEnd);
        end.setDate(end.getDate() + offsetDays);

        occurrences.push({ start, end });
      }
    }

    return occurrences.sort((a, b) => a.start.getTime() - b.start.getTime()).slice(0, count);
  }

  async create(cabinetId: string, dto: CreateAppointmentDto) {
    // 1. Verify patient belongs to cabinet
    const patient = await this.prisma.patient.findFirst({
      where: { id: dto.patientId, cabinetId },
    });
    if (!patient) {
      throw new NotFoundException('Patient non trouvé');
    }

    // 2. Verify practitioner belongs to cabinet
    const practitioner = await this.prisma.user.findFirst({
      where: { id: dto.practitionerId, cabinetId },
    });
    if (!practitioner) {
      throw new NotFoundException('Praticien non trouvé');
    }

    // 3. Verify session type
    await this.validateSessionType(cabinetId, dto.sessionType);

    const baseStart = new Date(dto.startTime);
    const baseEnd = new Date(dto.endTime);

    if (baseStart.getTime() >= baseEnd.getTime()) {
      throw new BadRequestException("L'heure de début doit être antérieure à l'heure de fin.");
    }

    const isRecurring =
      dto.recurrenceFrequency === RecurrenceFrequency.WEEKLY && dto.recurrenceCount && dto.recurrenceCount > 1;

    if (isRecurring) {
      const occurrences = this.getRecurrenceDates(baseStart, baseEnd, dto.recurrenceCount!, dto.recurrenceDays);

      // Verify availability & conflicts for ALL occurrences before saving
      for (const occ of occurrences) {
        await this.validateOperatingHours(cabinetId, occ.start, occ.end);
        await this.checkConflict(cabinetId, dto.practitionerId, occ.start, occ.end);
      }

      const recurrenceGroupId = randomUUID();

      return this.prisma.$transaction(async (tx) => {
        const creations = occurrences.map((occ) =>
          tx.appointment.create({
            data: {
              cabinetId,
              patientId: dto.patientId,
              practitionerId: dto.practitionerId,
              startTime: occ.start,
              endTime: occ.end,
              sessionType: dto.sessionType,
              status: AppointmentStatus.SCHEDULED,
              notes: dto.notes || null,
              recurrenceGroupId,
            },
          }),
        );
        const results = await Promise.all(creations);
        return { success: true, count: results.length, data: results };
      });
    } else {
      // Single appointment
      await this.validateOperatingHours(cabinetId, baseStart, baseEnd);
      await this.checkConflict(cabinetId, dto.practitionerId, baseStart, baseEnd);

      const appointment = await this.prisma.appointment.create({
        data: {
          cabinetId,
          patientId: dto.patientId,
          practitionerId: dto.practitionerId,
          startTime: baseStart,
          endTime: baseEnd,
          sessionType: dto.sessionType,
          status: AppointmentStatus.SCHEDULED,
          notes: dto.notes || null,
        },
      });

      return { success: true, count: 1, data: [appointment] };
    }
  }

  async findAll(cabinetId: string, query: QueryAppointmentDto) {
    const { patientId, practitionerId, startDate, endDate } = query;
    const where: any = { cabinetId };

    if (patientId) {
      where.patientId = patientId;
    }
    if (practitionerId) {
      where.practitionerId = practitionerId;
    }
    if (query.recurrenceGroupId) {
      where.recurrenceGroupId = query.recurrenceGroupId;
    }
    if (startDate || endDate) {
      where.startTime = {};
      if (startDate) {
        where.startTime.gte = new Date(startDate);
      }
      if (endDate) {
        where.startTime.lte = new Date(endDate);
      }
    }

    return this.prisma.appointment.findMany({
      where,
      orderBy: { startTime: 'asc' },
      include: {
        patient: {
          select: {
            id: true,
            firstName: true,
            lastName: true,
            phone: true,
            email: true,
          },
        },
        practitioner: {
          select: {
            id: true,
            firstName: true,
            lastName: true,
          },
        },
      },
    });
  }

  async findOne(cabinetId: string, id: string) {
    const appointment = await this.prisma.appointment.findFirst({
      where: { id, cabinetId },
      include: {
        patient: true,
        practitioner: true,
      },
    });

    if (!appointment) {
      throw new NotFoundException('Rendez-vous non trouvé');
    }

    return appointment;
  }

  async update(cabinetId: string, id: string, dto: UpdateAppointmentDto, changeSeries?: boolean) {
    const existing = await this.prisma.appointment.findFirst({
      where: { id, cabinetId },
    });
    if (!existing) {
      throw new NotFoundException('Rendez-vous non trouvé');
    }

    const start = dto.startTime ? new Date(dto.startTime) : existing.startTime;
    const end = dto.endTime ? new Date(dto.endTime) : existing.endTime;

    if (start.getTime() >= end.getTime()) {
      throw new BadRequestException("L'heure de début doit être antérieure à l'heure de fin.");
    }

    // If sessionType is modified, check cabinet config
    if (dto.sessionType) {
      await this.validateSessionType(cabinetId, dto.sessionType);
    }

    if (changeSeries && existing.recurrenceGroupId) {
      // Find all future appointments in the series
      const series = await this.prisma.appointment.findMany({
        where: {
          cabinetId,
          recurrenceGroupId: existing.recurrenceGroupId,
          startTime: { gte: existing.startTime },
        },
      });

      const seriesIds = series.map((s) => s.id);
      const timeOffsetMs = start.getTime() - existing.startTime.getTime();
      const durationMs = end.getTime() - start.getTime();

      // Check operating hours and practitioner overlaps for each rescheduled slot
      for (const appt of series) {
        let occStart = appt.startTime;
        let occEnd = appt.endTime;

        if (dto.startTime || dto.endTime) {
          occStart = new Date(appt.startTime.getTime() + timeOffsetMs);
          occEnd = new Date(occStart.getTime() + durationMs);
          await this.validateOperatingHours(cabinetId, occStart, occEnd);
          await this.checkConflictExcludingSeries(cabinetId, appt.practitionerId, occStart, occEnd, seriesIds);
        }
      }

      // Execute updates inside a transaction
      await this.prisma.$transaction(
        series.map((appt) => {
          const occStart = new Date(appt.startTime.getTime() + timeOffsetMs);
          const occEnd = new Date(occStart.getTime() + durationMs);

          return this.prisma.appointment.update({
            where: { id: appt.id },
            data: {
              startTime: dto.startTime || dto.endTime ? occStart : undefined,
              endTime: dto.startTime || dto.endTime ? occEnd : undefined,
              sessionType: dto.sessionType,
              status: dto.status,
              notes: dto.notes,
            },
          });
        }),
      );

      // Return updated primary item
      return this.prisma.appointment.findUnique({
        where: { id },
      });
    } else {
      // Single occurrence update
      if (dto.startTime || dto.endTime) {
        await this.validateOperatingHours(cabinetId, start, end);
        await this.checkConflict(cabinetId, existing.practitionerId, start, end, id);
      }

      return this.prisma.appointment.update({
        where: { id },
        data: {
          startTime: dto.startTime ? start : undefined,
          endTime: dto.endTime ? end : undefined,
          sessionType: dto.sessionType,
          status: dto.status,
          notes: dto.notes,
        },
      });
    }
  }

  async remove(cabinetId: string, id: string, changeSeries?: boolean) {
    const existing = await this.prisma.appointment.findFirst({
      where: { id, cabinetId },
    });
    if (!existing) {
      throw new NotFoundException('Rendez-vous non trouvé');
    }

    if (changeSeries && existing.recurrenceGroupId) {
      await this.prisma.appointment.deleteMany({
        where: {
          cabinetId,
          recurrenceGroupId: existing.recurrenceGroupId,
          startTime: { gte: existing.startTime },
        },
      });
    } else {
      await this.prisma.appointment.delete({
        where: { id },
      });
    }

    return { success: true };
  }
}
