import { Injectable, NotFoundException } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';
import { UpdateCabinetDto } from './dto/update-cabinet.dto';

@Injectable()
export class CabinetsService {
  constructor(private prisma: PrismaService) {}

  async findOne(id: string) {
    const cabinet = await this.prisma.cabinet.findUnique({
      where: { id },
    });
    if (!cabinet) {
      throw new NotFoundException('Cabinet non trouvé');
    }
    return cabinet;
  }

  async update(id: string, dto: UpdateCabinetDto) {
    const cabinet = await this.prisma.cabinet.findUnique({
      where: { id },
    });
    if (!cabinet) {
      throw new NotFoundException('Cabinet non trouvé');
    }

    return this.prisma.cabinet.update({
      where: { id },
      data: {
        name: dto.name,
        address: dto.address,
        logoUrl: dto.logoUrl,
        phone: dto.phone,
        email: dto.email,
        openingHours: dto.openingHours !== undefined ? dto.openingHours : undefined,
        sessionTypes: dto.sessionTypes !== undefined ? (dto.sessionTypes as any) : undefined,
      },
    });
  }
}
