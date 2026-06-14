import { api } from './api'
import type { Cabinet } from '../types/cabinet'

export const cabinetService = {
  async getCabinet(): Promise<Cabinet> {
    const res = await api.get('/cabinet')
    return res.data.data
  },

  async updateCabinet(payload: Partial<Cabinet>): Promise<Cabinet> {
    const res = await api.patch('/cabinet', payload)
    return res.data.data
  },
}

export default cabinetService
