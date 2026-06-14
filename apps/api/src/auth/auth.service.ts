import { Injectable, BadRequestException, UnauthorizedException } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { ConfigService } from '@nestjs/config';
import * as bcrypt from 'bcryptjs';
import { PrismaService } from '../prisma/prisma.service';
import { RegisterDto } from './dto/register.dto';
import { LoginDto } from './dto/login.dto';

export interface SanitizedUser {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  role: string;
  isActive: boolean;
  cabinetId: string;
}

@Injectable()
export class AuthService {
  constructor(
    private prisma: PrismaService,
    private jwtService: JwtService,
    private configService: ConfigService,
  ) {}

  async register(dto: RegisterDto) {
    const existingUser = await this.prisma.user.findUnique({
      where: { email: dto.email },
    });

    if (existingUser) {
      throw new BadRequestException('Un utilisateur avec cet email existe déjà');
    }

    const saltRounds = 10;
    const passwordHash = await bcrypt.hash(dto.password, saltRounds);

    const { user } = await this.prisma.$transaction(async (tx) => {
      const cabinet = await tx.cabinet.create({
        data: {
          name: dto.cabinetName,
          openingHours: {
            monday: '08:00-18:00',
            tuesday: '08:00-18:00',
            wednesday: '08:00-18:00',
            thursday: '08:00-18:00',
            friday: '08:00-18:00',
            saturday: '08:00-13:00',
            sunday: 'closed',
          },
          sessionTypes: [],
        },
      });

      const newUser = await tx.user.create({
        data: {
          cabinetId: cabinet.id,
          email: dto.email,
          passwordHash,
          firstName: dto.firstName,
          lastName: dto.lastName,
          role: 'PRATICIEN',
          isActive: true,
        },
      });

      return { cabinet, user: newUser };
    });

    const accessToken = this.generateAccessToken(user.id, user.email, user.cabinetId);
    const refreshToken = this.generateRefreshToken(user.id, user.email, user.cabinetId);

    return {
      user: this.sanitizeUser(user),
      accessToken,
      refreshToken,
    };
  }

  async login(dto: LoginDto) {
    const user = await this.prisma.user.findUnique({
      where: { email: dto.email },
    });

    if (!user) {
      throw new UnauthorizedException('Identifiants invalides');
    }

    if (!user.isActive) {
      throw new UnauthorizedException('Compte désactivé');
    }

    const isPasswordValid = await bcrypt.compare(dto.password, user.passwordHash);
    if (!isPasswordValid) {
      throw new UnauthorizedException('Identifiants invalides');
    }

    await this.prisma.user.update({
      where: { id: user.id },
      data: { lastLogin: new Date() },
    });

    const accessToken = this.generateAccessToken(user.id, user.email, user.cabinetId);
    const refreshToken = this.generateRefreshToken(user.id, user.email, user.cabinetId);

    return {
      user: this.sanitizeUser(user),
      accessToken,
      refreshToken,
    };
  }

  async refresh(refreshToken: string) {
    try {
      const refreshSecret =
        this.configService.get<string>('jwt.refreshSecret') || 'your-refresh-secret-key-change-in-production';
      const payload = this.jwtService.verify(refreshToken, {
        secret: refreshSecret,
      });

      const newAccessToken = this.generateAccessToken(payload.sub, payload.email, payload.cabinetId);
      return { accessToken: newAccessToken };
    } catch (err) {
      throw new UnauthorizedException('Token de rafraîchissement invalide ou expiré');
    }
  }

  private generateAccessToken(userId: string, email: string, cabinetId: string): string {
    const secret = this.configService.get<string>('jwt.secret') || 'your-super-secret-key-change-in-production';
    const expiresIn = this.configService.get<string>('jwt.expiresIn') || '15m';

    return this.jwtService.sign({ sub: userId, email, cabinetId }, { secret, expiresIn });
  }

  private generateRefreshToken(userId: string, email: string, cabinetId: string): string {
    const secret =
      this.configService.get<string>('jwt.refreshSecret') || 'your-refresh-secret-key-change-in-production';
    const expiresIn = this.configService.get<string>('jwt.refreshExpiresIn') || '7d';

    return this.jwtService.sign({ sub: userId, email, cabinetId }, { secret, expiresIn });
  }

  private sanitizeUser(user: any): SanitizedUser {
    return {
      id: user.id,
      email: user.email,
      firstName: user.firstName,
      lastName: user.lastName,
      role: user.role,
      isActive: user.isActive,
      cabinetId: user.cabinetId,
    };
  }
}
