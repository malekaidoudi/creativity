import { Controller, Get, Post, Patch, Delete, Body, Param, Query, UseGuards } from '@nestjs/common';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { RolesGuard } from '../auth/guards/roles.guard';
import { GetUser } from '../auth/decorators/get-user.decorator';
import { PaymentsService } from './payments.service';
import { CreatePaymentDto } from './dto/create-payment.dto';
import { UpdatePaymentDto } from './dto/update-payment.dto';
import { QueryPaymentDto } from './dto/query-payment.dto';

@Controller('payments')
@UseGuards(JwtAuthGuard, RolesGuard)
export class PaymentsController {
  constructor(private readonly paymentsService: PaymentsService) {}

  @Post()
  async create(@GetUser('cabinetId') cabinetId: string, @Body() dto: CreatePaymentDto) {
    return this.paymentsService.create(cabinetId, dto);
  }

  @Get()
  async findAll(@GetUser('cabinetId') cabinetId: string, @Query() query: QueryPaymentDto) {
    return this.paymentsService.findAll(cabinetId, query);
  }

  @Get(':id')
  async findOne(@GetUser('cabinetId') cabinetId: string, @Param('id') id: string) {
    return this.paymentsService.findOne(cabinetId, id);
  }

  @Patch(':id')
  async update(@GetUser('cabinetId') cabinetId: string, @Param('id') id: string, @Body() dto: UpdatePaymentDto) {
    return this.paymentsService.update(cabinetId, id, dto);
  }

  @Delete(':id')
  async remove(@GetUser('cabinetId') cabinetId: string, @Param('id') id: string) {
    return this.paymentsService.remove(cabinetId, id);
  }
}
