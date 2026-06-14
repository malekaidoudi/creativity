import { Injectable, BadRequestException, NotFoundException } from '@nestjs/common';
import * as bcrypt from 'bcryptjs';
import { PrismaService } from '../prisma/prisma.service';
import { CreateUserDto } from './dto/create-user.dto';
import { UpdateUserDto } from './dto/update-user.dto';
import { Role } from '@prisma/client';

export interface SanitizedUser {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  role: Role;
  isActive: boolean;
  cabinetId: string;
  lastLogin: Date | null;
  createdAt: Date;
  updatedAt: Date;
}

@Injectable()
export class UsersService {
  constructor(private prisma: PrismaService) {}

  async findAll(cabinetId: string): Promise<SanitizedUser[]> {
    const users = await this.prisma.user.findMany({
      where: { cabinetId },
      orderBy: { lastName: 'asc' },
    });
    return users.map((user) => this.sanitizeUser(user));
  }

  async findOne(cabinetId: string, id: string): Promise<SanitizedUser> {
    const user = await this.prisma.user.findFirst({
      where: { id, cabinetId },
    });
    if (!user) {
      throw new NotFoundException('Utilisateur non trouvé');
    }
    return this.sanitizeUser(user);
  }

  async create(cabinetId: string, dto: CreateUserDto): Promise<SanitizedUser> {
    const existing = await this.prisma.user.findUnique({
      where: { email: dto.email },
    });
    if (existing) {
      throw new BadRequestException('Un utilisateur avec cet email existe déjà');
    }

    const saltRounds = 10;
    const passwordHash = await bcrypt.hash(dto.password, saltRounds);

    const user = await this.prisma.user.create({
      data: {
        cabinetId,
        email: dto.email,
        passwordHash,
        firstName: dto.firstName,
        lastName: dto.lastName,
        role: dto.role,
        isActive: true,
      },
    });

    return this.sanitizeUser(user);
  }

  async update(cabinetId: string, id: string, dto: UpdateUserDto, currentUserId: string): Promise<SanitizedUser> {
    const user = await this.prisma.user.findFirst({
      where: { id, cabinetId },
    });
    if (!user) {
      throw new NotFoundException('Utilisateur non trouvé');
    }

    if (dto.email && dto.email !== user.email) {
      const existing = await this.prisma.user.findUnique({
        where: { email: dto.email },
      });
      if (existing) {
        throw new BadRequestException('Un utilisateur avec cet email existe déjà');
      }
    }

    // Safeguard checks if active status changes to false
    if (dto.isActive === false && user.isActive === true) {
      await this.validateDeactivationSafeguards(cabinetId, id, currentUserId, user.role);
    }

    let passwordHash = user.passwordHash;
    if (dto.password) {
      const saltRounds = 10;
      passwordHash = await bcrypt.hash(dto.password, saltRounds);
    }

    const updated = await this.prisma.user.update({
      where: { id },
      data: {
        email: dto.email,
        passwordHash,
        firstName: dto.firstName,
        lastName: dto.lastName,
        role: dto.role,
        isActive: dto.isActive,
      },
    });

    return this.sanitizeUser(updated);
  }

  async deactivate(cabinetId: string, id: string, currentUserId: string): Promise<SanitizedUser> {
    const user = await this.prisma.user.findFirst({
      where: { id, cabinetId },
    });
    if (!user) {
      throw new NotFoundException('Utilisateur non trouvé');
    }

    await this.validateDeactivationSafeguards(cabinetId, id, currentUserId, user.role);

    const updated = await this.prisma.user.update({
      where: { id },
      data: { isActive: false },
    });

    return this.sanitizeUser(updated);
  }

  private async validateDeactivationSafeguards(
    cabinetId: string,
    targetUserId: string,
    currentUserId: string,
    targetUserRole: Role,
  ) {
    // 1. Prevent self-deactivation
    if (targetUserId === currentUserId) {
      throw new BadRequestException('Vous ne pouvez pas désactiver votre propre compte');
    }

    // 2. Prevent deactivating the last active practitioner
    if (targetUserRole === Role.PRATICIEN) {
      const activePractitioners = await this.prisma.user.count({
        where: {
          cabinetId,
          role: Role.PRATICIEN,
          isActive: true,
        },
      });
      if (activePractitioners <= 1) {
        throw new BadRequestException('Le cabinet doit conserver au moins un praticien actif');
      }
    }
  }

  private sanitizeUser(user: any): SanitizedUser {
    return {
      id: user.id,
      email: user.email,
      firstName: user.firstName,
      lastName: user.lastName,
      role: user.role,
      isActive: user.isActive,
      cabinetId: user.cabinetId,
      lastLogin: user.lastLogin,
      createdAt: user.createdAt,
      updatedAt: user.updatedAt,
    };
  }
}
