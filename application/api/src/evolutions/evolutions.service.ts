import { Injectable, NotFoundException } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';
import { CreateEvolutionDto } from './dto/create-evolution.dto';
import { UpdateEvolutionDto } from './dto/update-evolution.dto';

@Injectable()
export class EvolutionsService {
  constructor(private readonly prisma: PrismaService) {}

  async create(cabinetId: string, patientId: string, practitionerId: string, dto: CreateEvolutionDto) {
    // 1. Verify patient belongs to cabinet
    const patient = await this.prisma.patient.findFirst({
      where: { id: patientId, cabinetId },
    });
    if (!patient) {
      throw new NotFoundException('Patient non trouvé');
    }

    // 2. Verify appointment belongs to patient and cabinet
    const appointment = await this.prisma.appointment.findFirst({
      where: { id: dto.appointmentId, patientId, cabinetId },
    });
    if (!appointment) {
      throw new NotFoundException('Rendez-vous non trouvé');
    }

    const date = dto.date ? new Date(dto.date) : new Date();

    return this.prisma.evolution.create({
      data: {
        cabinetId,
        patientId,
        appointmentId: dto.appointmentId,
        practitionerId,
        date,
        objectives: dto.objectives || null,
        exercises: dto.exercises || null,
        notes: dto.notes || null,
        painLevel: dto.painLevel !== undefined ? dto.painLevel : null,
      },
    });
  }

  async findAll(cabinetId: string, patientId: string) {
    // Verify patient belongs to cabinet
    const patient = await this.prisma.patient.findFirst({
      where: { id: patientId, cabinetId },
    });
    if (!patient) {
      throw new NotFoundException('Patient non trouvé');
    }

    return this.prisma.evolution.findMany({
      where: { patientId, cabinetId },
      orderBy: { date: 'desc' },
    });
  }

  async findOne(cabinetId: string, patientId: string, id: string) {
    const evolution = await this.prisma.evolution.findFirst({
      where: { id, patientId, cabinetId },
    });
    if (!evolution) {
      throw new NotFoundException("Note d'évolution non trouvée");
    }
    return evolution;
  }

  async update(cabinetId: string, patientId: string, id: string, dto: UpdateEvolutionDto) {
    const existing = await this.prisma.evolution.findFirst({
      where: { id, patientId, cabinetId },
    });
    if (!existing) {
      throw new NotFoundException("Note d'évolution non trouvée");
    }

    const date = dto.date ? new Date(dto.date) : undefined;

    return this.prisma.evolution.update({
      where: { id },
      data: {
        date,
        objectives: dto.objectives,
        exercises: dto.exercises,
        notes: dto.notes,
        painLevel: dto.painLevel,
      },
    });
  }

  async remove(cabinetId: string, patientId: string, id: string) {
    const existing = await this.prisma.evolution.findFirst({
      where: { id, patientId, cabinetId },
    });
    if (!existing) {
      throw new NotFoundException("Note d'évolution non trouvée");
    }

    await this.prisma.evolution.delete({
      where: { id },
    });

    return { success: true };
  }
}
