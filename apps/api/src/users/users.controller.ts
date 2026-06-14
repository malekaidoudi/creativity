import { Controller, Get, Post, Patch, Delete, Body, Param, UseGuards } from '@nestjs/common';
import { Role } from '@prisma/client';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { RolesGuard } from '../auth/guards/roles.guard';
import { Roles } from '../auth/decorators/roles.decorator';
import { GetUser } from '../auth/decorators/get-user.decorator';
import { UsersService, SanitizedUser } from './users.service';
import { CreateUserDto } from './dto/create-user.dto';
import { UpdateUserDto } from './dto/update-user.dto';

@Controller('cabinet/users')
@UseGuards(JwtAuthGuard, RolesGuard)
@Roles(Role.PRATICIEN)
export class UsersController {
  constructor(private readonly usersService: UsersService) {}

  @Get()
  async findAll(@GetUser('cabinetId') cabinetId: string): Promise<SanitizedUser[]> {
    return this.usersService.findAll(cabinetId);
  }

  @Post()
  async create(@GetUser('cabinetId') cabinetId: string, @Body() dto: CreateUserDto): Promise<SanitizedUser> {
    return this.usersService.create(cabinetId, dto);
  }

  @Patch(':id')
  async update(
    @GetUser('cabinetId') cabinetId: string,
    @GetUser('id') currentUserId: string,
    @Param('id') id: string,
    @Body() dto: UpdateUserDto,
  ): Promise<SanitizedUser> {
    return this.usersService.update(cabinetId, id, dto, currentUserId);
  }

  @Delete(':id')
  async deactivate(
    @GetUser('cabinetId') cabinetId: string,
    @GetUser('id') currentUserId: string,
    @Param('id') id: string,
  ): Promise<SanitizedUser> {
    return this.usersService.deactivate(cabinetId, id, currentUserId);
  }
}
