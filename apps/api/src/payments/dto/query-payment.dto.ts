import { IsOptional, IsUUID, IsDateString, IsEnum } from 'class-validator';
import { PaymentMethod } from '@prisma/client';

export class QueryPaymentDto {
  @IsOptional()
  @IsUUID('4', { message: 'ID de patient invalide' })
  patientId?: string;

  @IsOptional()
  @IsDateString({}, { message: 'Date de début invalide' })
  startDate?: string;

  @IsOptional()
  @IsDateString({}, { message: 'Date de fin invalide' })
  endDate?: string;

  @IsOptional()
  @IsEnum(PaymentMethod, { message: 'Mode de paiement invalide' })
  paymentMethod?: PaymentMethod;
}
