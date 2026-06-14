import { IsString, IsOptional, IsUUID, IsDateString, IsEnum, IsBoolean, IsNumber, Min } from 'class-validator';
import { Type } from 'class-transformer';
import { PaymentMethod } from '@prisma/client';

export class UpdatePaymentDto {
  @IsOptional()
  @IsUUID('4', { message: 'ID de patient invalide' })
  patientId?: string;

  @IsOptional()
  @IsUUID('4', { message: 'ID de rendez-vous invalide' })
  appointmentId?: string;

  @IsOptional()
  @Type(() => Number)
  @IsNumber({}, { message: 'Le montant doit être un nombre' })
  @Min(0, { message: 'Le montant ne peut pas être négatif' })
  amount?: number;

  @IsOptional()
  @IsEnum(PaymentMethod, { message: 'Mode de paiement invalide' })
  paymentMethod?: PaymentMethod;

  @IsOptional()
  @IsBoolean({ message: 'La valeur de prise en charge CNAM doit être un booléen' })
  isCnam?: boolean;

  @IsOptional()
  @IsString({ message: 'La référence CNAM doit être une chaîne de caractères' })
  cnamReference?: string;

  @IsOptional()
  @IsString({ message: 'Les notes doivent être une chaîne de caractères' })
  notes?: string;

  @IsOptional()
  @IsDateString({}, { message: 'Date de paiement invalide' })
  paymentDate?: string;
}
