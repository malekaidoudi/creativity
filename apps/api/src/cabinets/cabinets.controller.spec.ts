import { Test, TestingModule } from '@nestjs/testing';
import { CabinetsController } from './cabinets.controller';
import { CabinetsService } from './cabinets.service';

describe('CabinetsController', () => {
  let controller: CabinetsController;
  let service: CabinetsService;

  const mockCabinetsService = {
    findOne: jest.fn(),
    update: jest.fn(),
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      controllers: [CabinetsController],
      providers: [{ provide: CabinetsService, useValue: mockCabinetsService }],
    }).compile();

    controller = module.get<CabinetsController>(CabinetsController);
    service = module.get<CabinetsService>(CabinetsService);

    jest.clearAllMocks();
  });

  it('should be defined', () => {
    expect(controller).toBeDefined();
  });

  describe('findOne', () => {
    it('should return cabinet settings', async () => {
      const mockCabinet = { id: 'cab_123', name: 'Kine Cabinet' };
      mockCabinetsService.findOne.mockResolvedValue(mockCabinet);

      const result = await controller.findOne('cab_123');
      expect(result).toEqual(mockCabinet);
      expect(service.findOne).toHaveBeenCalledWith('cab_123');
    });
  });

  describe('update', () => {
    it('should update cabinet settings', async () => {
      const dto = { name: 'Kine Cabinet New' };
      const mockCabinet = { id: 'cab_123', name: 'Kine Cabinet New' };
      mockCabinetsService.update.mockResolvedValue(mockCabinet);

      const result = await controller.update('cab_123', dto);
      expect(result).toEqual(mockCabinet);
      expect(service.update).toHaveBeenCalledWith('cab_123', dto);
    });
  });
});
