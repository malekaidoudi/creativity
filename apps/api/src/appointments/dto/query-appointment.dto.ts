import { IsOptional, IsUUID, IsDateString } from 'class-validator';

export class QueryAppointmentDto {
  @IsOptional()
  @IsUUID('4', { message: 'ID de patient invalide' })
  patientId?: string;

  @IsOptional()
  @IsUUID('4', { message: 'ID de praticien invalide' })
  practitionerId?: string;

  @IsOptional()
  @IsDateString({}, { message: 'Date de début de filtrage invalide' })
  startDate?: string;

  @IsOptional()
  @IsDateString({}, { message: 'Date de fin de filtrage invalide' })
  endDate?: string;

  @IsOptional()
  @IsUUID('4', { message: 'ID de groupe de récurrence invalide' })
  recurrenceGroupId?: string;
}
