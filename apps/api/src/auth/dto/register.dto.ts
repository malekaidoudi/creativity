import { IsEmail, IsString, MinLength } from 'class-validator';

export class RegisterDto {
  @IsString()
  @MinLength(2, { message: 'Le nom du cabinet doit faire au moins 2 caractères' })
  cabinetName!: string;

  @IsString()
  @MinLength(2, { message: 'Le prénom doit faire au moins 2 caractères' })
  firstName!: string;

  @IsString()
  @MinLength(2, { message: 'Le nom doit faire au moins 2 caractères' })
  lastName!: string;

  @IsEmail({}, { message: 'Adresse email invalide' })
  email!: string;

  @IsString()
  @MinLength(8, { message: 'Le mot de passe doit faire au moins 8 caractères' })
  password!: string;
}
