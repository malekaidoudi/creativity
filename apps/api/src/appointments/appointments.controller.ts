import { Controller, Get, Post, Patch, Delete, Body, Param, Query, UseGuards } from '@nestjs/common';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { RolesGuard } from '../auth/guards/roles.guard';
import { GetUser } from '../auth/decorators/get-user.decorator';
import { AppointmentsService } from './appointments.service';
import { CreateAppointmentDto } from './dto/create-appointment.dto';
import { UpdateAppointmentDto } from './dto/update-appointment.dto';
import { QueryAppointmentDto } from './dto/query-appointment.dto';

@Controller('appointments')
@UseGuards(JwtAuthGuard, RolesGuard)
export class AppointmentsController {
  constructor(private readonly appointmentsService: AppointmentsService) {}

  @Post()
  async create(@GetUser('cabinetId') cabinetId: string, @Body() dto: CreateAppointmentDto) {
    return this.appointmentsService.create(cabinetId, dto);
  }

  @Get()
  async findAll(@GetUser('cabinetId') cabinetId: string, @Query() query: QueryAppointmentDto) {
    return this.appointmentsService.findAll(cabinetId, query);
  }

  @Get(':id')
  async findOne(@GetUser('cabinetId') cabinetId: string, @Param('id') id: string) {
    return this.appointmentsService.findOne(cabinetId, id);
  }

  @Patch(':id')
  async update(
    @GetUser('cabinetId') cabinetId: string,
    @Param('id') id: string,
    @Body() dto: UpdateAppointmentDto,
    @Query('changeSeries') changeSeries?: string,
  ) {
    const isSeries = changeSeries === 'true';
    return this.appointmentsService.update(cabinetId, id, dto, isSeries);
  }

  @Delete(':id')
  async remove(
    @GetUser('cabinetId') cabinetId: string,
    @Param('id') id: string,
    @Query('changeSeries') changeSeries?: string,
  ) {
    const isSeries = changeSeries === 'true';
    return this.appointmentsService.remove(cabinetId, id, isSeries);
  }
}
