import { Controller, Get, Patch, Body, UseGuards } from '@nestjs/common';
import { Role } from '@prisma/client';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { RolesGuard } from '../auth/guards/roles.guard';
import { Roles } from '../auth/decorators/roles.decorator';
import { GetUser } from '../auth/decorators/get-user.decorator';
import { CabinetsService } from './cabinets.service';
import { UpdateCabinetDto } from './dto/update-cabinet.dto';

@Controller('cabinet')
@UseGuards(JwtAuthGuard, RolesGuard)
export class CabinetsController {
  constructor(private readonly cabinetsService: CabinetsService) {}

  @Get()
  async findOne(@GetUser('cabinetId') cabinetId: string) {
    return this.cabinetsService.findOne(cabinetId);
  }

  @Patch()
  @Roles(Role.PRATICIEN)
  async update(@GetUser('cabinetId') cabinetId: string, @Body() dto: UpdateCabinetDto) {
    return this.cabinetsService.update(cabinetId, dto);
  }
}
