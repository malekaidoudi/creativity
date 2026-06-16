import { IsInt, IsNumber, IsString, Max, Min, MinLength } from 'class-validator';

export class SessionTypeDto {
  @IsString()
  @MinLength(2, { message: 'Le nom du type de séance doit faire au moins 2 caractères' })
  name!: string;

  @IsInt({ message: 'La durée doit être un entier' })
  @Min(5, { message: 'La durée minimale est de 5 minutes' })
  @Max(240, { message: 'La durée maximale est de 240 minutes' })
  duration!: number;

  @IsNumber({}, { message: 'Le prix doit être un nombre' })
  @Min(0, { message: 'Le prix ne peut pas être négatif' })
  price!: number;
}
