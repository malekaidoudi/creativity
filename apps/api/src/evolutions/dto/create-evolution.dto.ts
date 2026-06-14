import { IsString, IsOptional, IsInt, Min, Max, IsUUID, IsDateString } from 'class-validator';

export class CreateEvolutionDto {
  @IsUUID('4', { message: 'ID de rendez-vous invalide' })
  appointmentId!: string;

  @IsOptional()
  @IsDateString({}, { message: 'Date de séance invalide' })
  date?: string;

  @IsOptional()
  @IsString()
  objectives?: string;

  @IsOptional()
  @IsString()
  exercises?: string;

  @IsOptional()
  @IsString()
  notes?: string;

  @IsOptional()
  @IsInt({ message: 'Le niveau de douleur doit être un entier' })
  @Min(0, { message: 'Le niveau de douleur ne peut pas être inférieur à 0' })
  @Max(10, { message: 'Le niveau de douleur ne peut pas être supérieur à 10' })
  painLevel?: number;
}
