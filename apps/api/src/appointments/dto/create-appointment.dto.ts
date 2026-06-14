import { IsString, IsOptional, IsUUID, IsDateString, IsEnum, IsArray, IsInt, Min, Max } from 'class-validator';

export enum RecurrenceFrequency {
  WEEKLY = 'weekly',
  NONE = 'none',
}

export class CreateAppointmentDto {
  @IsUUID('4', { message: 'ID de patient invalide' })
  patientId!: string;

  @IsUUID('4', { message: 'ID de praticien invalide' })
  practitionerId!: string;

  @IsDateString({}, { message: 'Heure de début invalide' })
  startTime!: string;

  @IsDateString({}, { message: 'Heure de fin invalide' })
  endTime!: string;

  @IsString({ message: 'Le type de séance doit être une chaîne de caractères' })
  sessionType!: string;

  @IsOptional()
  @IsString({ message: 'Les notes doivent être une chaîne de caractères' })
  notes?: string;

  // Recurrence params
  @IsOptional()
  @IsEnum(RecurrenceFrequency, { message: 'Fréquence de récurrence invalide' })
  recurrenceFrequency?: RecurrenceFrequency;

  @IsOptional()
  @IsInt({ message: 'Le nombre de récurrences doit être un entier' })
  @Min(1, { message: 'Le nombre de récurrences doit être au moins 1' })
  @Max(12, { message: 'Le nombre maximum de récurrences est de 12' })
  recurrenceCount?: number;

  @IsOptional()
  @IsArray({ message: 'Les jours de récurrence doivent être sous forme de tableau' })
  @IsString({ each: true, message: 'Chaque jour de récurrence doit être une chaîne' })
  recurrenceDays?: string[];
}
