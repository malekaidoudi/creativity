import { IsString, MinLength, IsOptional, IsDateString, IsEmail, IsNumber, Min, IsObject } from 'class-validator';
import { Type } from 'class-transformer';

export class UpdatePatientDto {
  @IsOptional()
  @IsString()
  @MinLength(2, { message: 'Le prénom doit faire au moins 2 caractères' })
  firstName?: string;

  @IsOptional()
  @IsString()
  @MinLength(2, { message: 'Le nom doit faire au moins 2 caractères' })
  lastName?: string;

  @IsOptional()
  @IsDateString({}, { message: 'Date de naissance invalide' })
  birthDate?: string;

  @IsOptional()
  @IsString()
  phone?: string;

  @IsOptional()
  @IsEmail({}, { message: 'Adresse email invalide' })
  email?: string;

  @IsOptional()
  @IsString()
  address?: string;

  @IsOptional()
  @IsString()
  profession?: string;

  @IsOptional()
  @IsString()
  cnamNumber?: string;

  @IsOptional()
  @IsString()
  cnamFiliere?: string;

  @IsOptional()
  @Type(() => Number)
  @IsNumber({}, { message: 'Le plafond CNAM doit être un nombre' })
  @Min(0, { message: 'Le plafond CNAM ne peut pas être négatif' })
  cnamCeiling?: number;

  @IsOptional()
  @IsString()
  anamnesis?: string;

  @IsOptional()
  @IsObject({ message: "L'évaluation initiale doit être un objet" })
  initialEvaluation?: any;
}
