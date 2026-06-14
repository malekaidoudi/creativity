import { IsString, IsOptional, IsDateString, IsEnum } from 'class-validator';
import { AppointmentStatus } from '@prisma/client';

export class UpdateAppointmentDto {
  @IsOptional()
  @IsDateString({}, { message: 'Heure de début invalide' })
  startTime?: string;

  @IsOptional()
  @IsDateString({}, { message: 'Heure de fin invalide' })
  endTime?: string;

  @IsOptional()
  @IsString({ message: 'Le type de séance doit être une chaîne de caractères' })
  sessionType?: string;

  @IsOptional()
  @IsString({ message: 'Les notes doivent être une chaîne de caractères' })
  notes?: string;

  @IsOptional()
  @IsEnum(AppointmentStatus, { message: 'Statut de rendez-vous invalide' })
  status?: AppointmentStatus;
}
