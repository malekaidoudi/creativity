import { Module } from '@nestjs/common';
import { EvolutionsService } from './evolutions.service';
import { EvolutionsController } from './evolutions.controller';
import { PrismaModule } from '../prisma/prisma.module';

@Module({
  imports: [PrismaModule],
  controllers: [EvolutionsController],
  providers: [EvolutionsService],
  exports: [EvolutionsService],
})
export class EvolutionsModule {}
