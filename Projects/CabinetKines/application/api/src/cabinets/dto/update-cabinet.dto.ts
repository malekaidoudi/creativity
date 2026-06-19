import { Type } from 'class-transformer';
import { IsArray, IsEmail, IsObject, IsOptional, IsString, MinLength, ValidateNested } from 'class-validator';
import { SessionTypeDto } from './session-type.dto';

export class UpdateCabinetDto {
  @IsOptional()
  @IsString()
  @MinLength(2, { message: 'Le nom du cabinet doit faire au moins 2 caractères' })
  name?: string;

  @IsOptional()
  @IsString()
  address?: string;

  @IsOptional()
  @IsString()
  logoUrl?: string;

  @IsOptional()
  @IsString()
  phone?: string;

  @IsOptional()
  @IsEmail({}, { message: 'Adresse email invalide' })
  email?: string;

  @IsOptional()
  @IsObject({ message: "Les horaires d'ouverture doivent être un objet valide" })
  openingHours?: Record<string, string>;

  @IsOptional()
  @IsArray({ message: 'Les types de séances doivent être une liste' })
  @ValidateNested({ each: true })
  @Type(() => SessionTypeDto)
  sessionTypes?: SessionTypeDto[];
}
