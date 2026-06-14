import { Injectable, NotFoundException, ForbiddenException } from '@nestjs/common';
import { Role } from '@prisma/client';
import { PrismaService } from '../prisma/prisma.service';
import { CreatePatientDto } from './dto/create-patient.dto';
import { UpdatePatientDto } from './dto/update-patient.dto';
import { QueryPatientDto } from './dto/query-patient.dto';

@Injectable()
export class PatientsService {
  constructor(private readonly prisma: PrismaService) {}

  private sanitizePatient(patient: any, role: Role) {
    if (!patient) return null;
    const sanitized = { ...patient };

    // Convert decimal database type to standard JS numbers for cleaner API payloads
    if (sanitized.cnamCeiling) {
      sanitized.cnamCeiling = Number(sanitized.cnamCeiling);
    }

    if (role === Role.SECRETAIRE) {
      delete sanitized.anamnesis;
      delete sanitized.initialEvaluation;
    }

    return sanitized;
  }

  async create(cabinetId: string, dto: CreatePatientDto, role: Role) {
    // Role protection for medical fields
    if (role === Role.SECRETAIRE && (dto.anamnesis !== undefined || dto.initialEvaluation !== undefined)) {
      throw new ForbiddenException('Les secrétaires ne sont pas autorisées à renseigner des données médicales.');
    }

    const birthDate = dto.birthDate ? new Date(dto.birthDate) : null;

    const patient = await this.prisma.patient.create({
      data: {
        cabinetId,
        firstName: dto.firstName,
        lastName: dto.lastName,
        birthDate,
        phone: dto.phone || null,
        email: dto.email || null,
        address: dto.address || null,
        profession: dto.profession || null,
        cnamNumber: dto.cnamNumber || null,
        cnamFiliere: dto.cnamFiliere || null,
        cnamCeiling: dto.cnamCeiling !== undefined ? dto.cnamCeiling : null,
        anamnesis: dto.anamnesis || null,
        initialEvaluation: dto.initialEvaluation || null,
      },
    });

    return this.sanitizePatient(patient, role);
  }

  async findAll(cabinetId: string, query: QueryPatientDto, role: Role) {
    const { search, isCnam, page = 1, limit = 10 } = query;
    const skip = (page - 1) * limit;

    const conditions: any[] = [{ cabinetId }];

    if (search) {
      conditions.push({
        OR: [
          { firstName: { contains: search, mode: 'insensitive' } },
          { lastName: { contains: search, mode: 'insensitive' } },
          { phone: { contains: search, mode: 'insensitive' } },
          { cnamNumber: { contains: search, mode: 'insensitive' } },
        ],
      });
    }

    if (isCnam !== undefined) {
      if (isCnam === true) {
        conditions.push({
          cnamNumber: { not: null, notIn: [''] },
        });
      } else {
        conditions.push({
          OR: [{ cnamNumber: null }, { cnamNumber: '' }],
        });
      }
    }

    const whereClause = { AND: conditions };

    const [total, patients] = await Promise.all([
      this.prisma.patient.count({ where: whereClause }),
      this.prisma.patient.findMany({
        where: whereClause,
        skip,
        take: limit,
        orderBy: { lastName: 'asc' },
      }),
    ]);

    const sanitizedPatients = patients.map((p) => this.sanitizePatient(p, role));

    return {
      success: true,
      data: sanitizedPatients,
      meta: {
        total,
        page,
        limit,
        totalPages: Math.ceil(total / limit),
      },
    };
  }

  async findOne(cabinetId: string, id: string, role: Role) {
    const patient = await this.prisma.patient.findFirst({
      where: { id, cabinetId },
    });

    if (!patient) {
      throw new NotFoundException('Patient non trouvé');
    }

    return this.sanitizePatient(patient, role);
  }

  async update(cabinetId: string, id: string, dto: UpdatePatientDto, role: Role) {
    const existing = await this.prisma.patient.findFirst({
      where: { id, cabinetId },
    });

    if (!existing) {
      throw new NotFoundException('Patient non trouvé');
    }

    // Role protection for medical fields
    if (role === Role.SECRETAIRE && (dto.anamnesis !== undefined || dto.initialEvaluation !== undefined)) {
      throw new ForbiddenException('Les secrétaires ne sont pas autorisées à modifier des données médicales.');
    }

    const birthDate = dto.birthDate !== undefined ? (dto.birthDate ? new Date(dto.birthDate) : null) : undefined;

    const patient = await this.prisma.patient.update({
      where: { id },
      data: {
        firstName: dto.firstName,
        lastName: dto.lastName,
        birthDate,
        phone: dto.phone,
        email: dto.email,
        address: dto.address,
        profession: dto.profession,
        cnamNumber: dto.cnamNumber,
        cnamFiliere: dto.cnamFiliere,
        cnamCeiling: dto.cnamCeiling,
        anamnesis: dto.anamnesis,
        initialEvaluation: dto.initialEvaluation,
      },
    });

    return this.sanitizePatient(patient, role);
  }

  async remove(cabinetId: string, id: string) {
    const existing = await this.prisma.patient.findFirst({
      where: { id, cabinetId },
    });

    if (!existing) {
      throw new NotFoundException('Patient non trouvé');
    }

    await this.prisma.patient.delete({
      where: { id },
    });

    return { success: true };
  }
}
