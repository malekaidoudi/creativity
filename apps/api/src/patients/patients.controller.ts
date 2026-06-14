import { Controller, Get, Post, Patch, Delete, Body, Param, Query, UseGuards } from '@nestjs/common';
import { Role } from '@prisma/client';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { RolesGuard } from '../auth/guards/roles.guard';
import { Roles } from '../auth/decorators/roles.decorator';
import { GetUser } from '../auth/decorators/get-user.decorator';
import { PatientsService } from './patients.service';
import { CreatePatientDto } from './dto/create-patient.dto';
import { UpdatePatientDto } from './dto/update-patient.dto';
import { QueryPatientDto } from './dto/query-patient.dto';

@Controller('patients')
@UseGuards(JwtAuthGuard, RolesGuard)
export class PatientsController {
  constructor(private readonly patientsService: PatientsService) {}

  @Post()
  async create(@GetUser('cabinetId') cabinetId: string, @GetUser('role') role: Role, @Body() dto: CreatePatientDto) {
    return this.patientsService.create(cabinetId, dto, role);
  }

  @Get()
  async findAll(@GetUser('cabinetId') cabinetId: string, @GetUser('role') role: Role, @Query() query: QueryPatientDto) {
    return this.patientsService.findAll(cabinetId, query, role);
  }

  @Get(':id')
  async findOne(@GetUser('cabinetId') cabinetId: string, @GetUser('role') role: Role, @Param('id') id: string) {
    return this.patientsService.findOne(cabinetId, id, role);
  }

  @Patch(':id')
  async update(
    @GetUser('cabinetId') cabinetId: string,
    @GetUser('role') role: Role,
    @Param('id') id: string,
    @Body() dto: UpdatePatientDto,
  ) {
    return this.patientsService.update(cabinetId, id, dto, role);
  }

  @Delete(':id')
  @Roles(Role.PRATICIEN)
  async remove(@GetUser('cabinetId') cabinetId: string, @Param('id') id: string) {
    return this.patientsService.remove(cabinetId, id);
  }
}
