import { Controller, Get, Post, Patch, Delete, Body, Param, UseGuards } from '@nestjs/common';
import { Role } from '@prisma/client';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { RolesGuard } from '../auth/guards/roles.guard';
import { Roles } from '../auth/decorators/roles.decorator';
import { GetUser } from '../auth/decorators/get-user.decorator';
import { EvolutionsService } from './evolutions.service';
import { CreateEvolutionDto } from './dto/create-evolution.dto';
import { UpdateEvolutionDto } from './dto/update-evolution.dto';

@Controller('patients/:patientId/evolutions')
@UseGuards(JwtAuthGuard, RolesGuard)
@Roles(Role.PRATICIEN)
export class EvolutionsController {
  constructor(private readonly evolutionsService: EvolutionsService) {}

  @Post()
  async create(
    @GetUser('cabinetId') cabinetId: string,
    @GetUser('id') currentUserId: string,
    @Param('patientId') patientId: string,
    @Body() dto: CreateEvolutionDto,
  ) {
    return this.evolutionsService.create(cabinetId, patientId, currentUserId, dto);
  }

  @Get()
  async findAll(@GetUser('cabinetId') cabinetId: string, @Param('patientId') patientId: string) {
    return this.evolutionsService.findAll(cabinetId, patientId);
  }

  @Get(':id')
  async findOne(
    @GetUser('cabinetId') cabinetId: string,
    @Param('patientId') patientId: string,
    @Param('id') id: string,
  ) {
    return this.evolutionsService.findOne(cabinetId, patientId, id);
  }

  @Patch(':id')
  async update(
    @GetUser('cabinetId') cabinetId: string,
    @Param('patientId') patientId: string,
    @Param('id') id: string,
    @Body() dto: UpdateEvolutionDto,
  ) {
    return this.evolutionsService.update(cabinetId, patientId, id, dto);
  }

  @Delete(':id')
  async remove(
    @GetUser('cabinetId') cabinetId: string,
    @Param('patientId') patientId: string,
    @Param('id') id: string,
  ) {
    return this.evolutionsService.remove(cabinetId, patientId, id);
  }
}
