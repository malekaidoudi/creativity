import { Test, TestingModule } from '@nestjs/testing';
import { NotFoundException } from '@nestjs/common';
import { CabinetsService } from './cabinets.service';
import { PrismaService } from '../prisma/prisma.service';

describe('CabinetsService', () => {
  let service: CabinetsService;

  const mockPrismaService = {
    cabinet: {
      findUnique: jest.fn(),
      update: jest.fn(),
    },
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [CabinetsService, { provide: PrismaService, useValue: mockPrismaService }],
    }).compile();

    service = module.get<CabinetsService>(CabinetsService);

    jest.clearAllMocks();
  });

  it('should be defined', () => {
    expect(service).toBeDefined();
  });

  describe('findOne', () => {
    it('should return the cabinet if found', async () => {
      const mockCabinet = {
        id: 'cabinet_id',
        name: 'Cabinet test',
        address: 'Tunis',
        logoUrl: 'logo.png',
        phone: '12345678',
        email: 'cab@kine.tn',
        openingHours: {},
        sessionTypes: [],
      };
      mockPrismaService.cabinet.findUnique.mockResolvedValue(mockCabinet);

      const result = await service.findOne('cabinet_id');
      expect(result).toEqual(mockCabinet);
      expect(mockPrismaService.cabinet.findUnique).toHaveBeenCalledWith({
        where: { id: 'cabinet_id' },
      });
    });

    it('should throw NotFoundException if cabinet not found', async () => {
      mockPrismaService.cabinet.findUnique.mockResolvedValue(null);

      await expect(service.findOne('cabinet_id')).rejects.toThrow(new NotFoundException('Cabinet non trouvé'));
    });
  });

  describe('update', () => {
    const updateDto = {
      name: 'Cabinet Updated',
      address: 'Sousse',
      logoUrl: 'logo2.png',
      phone: '87654321',
      email: 'cab_upd@kine.tn',
      openingHours: { Monday: '08:00-17:00' },
      sessionTypes: [{ name: 'Massage', duration: 30, price: 50 }],
    };

    it('should update and return the cabinet if found', async () => {
      const mockCabinet = { id: 'cabinet_id', name: 'Cabinet test' };
      const mockUpdatedCabinet = { id: 'cabinet_id', ...updateDto };

      mockPrismaService.cabinet.findUnique.mockResolvedValue(mockCabinet);
      mockPrismaService.cabinet.update.mockResolvedValue(mockUpdatedCabinet);

      const result = await service.update('cabinet_id', updateDto);
      expect(result).toEqual(mockUpdatedCabinet);

      expect(mockPrismaService.cabinet.findUnique).toHaveBeenCalledWith({
        where: { id: 'cabinet_id' },
      });
      expect(mockPrismaService.cabinet.update).toHaveBeenCalledWith({
        where: { id: 'cabinet_id' },
        data: {
          name: updateDto.name,
          address: updateDto.address,
          logoUrl: updateDto.logoUrl,
          phone: updateDto.phone,
          email: updateDto.email,
          openingHours: updateDto.openingHours,
          sessionTypes: updateDto.sessionTypes,
        },
      });
    });

    it('should throw NotFoundException on update if cabinet not found', async () => {
      mockPrismaService.cabinet.findUnique.mockResolvedValue(null);

      await expect(service.update('cabinet_id', updateDto)).rejects.toThrow(
        new NotFoundException('Cabinet non trouvé'),
      );
      expect(mockPrismaService.cabinet.update).not.toHaveBeenCalled();
    });
  });
});
