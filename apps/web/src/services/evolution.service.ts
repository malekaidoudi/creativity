import { api } from './api'
import type { Evolution } from '../types/evolution'

export const evolutionService = {
  async getEvolutions(patientId: string): Promise<Evolution[]> {
    const res = await api.get(`/patients/${patientId}/evolutions`)
    return res.data.data
  },

  async createEvolution(
    patientId: string,
    payload: {
      appointmentId?: string | null
      objectives?: string | null
      exercises?: string | null
      notes?: string | null
      painLevel?: number | null
    },
  ): Promise<Evolution> {
    const res = await api.post(`/patients/${patientId}/evolutions`, payload)
    return res.data.data
  },

  async updateEvolution(
    patientId: string,
    id: string,
    payload: {
      appointmentId?: string | null
      objectives?: string | null
      exercises?: string | null
      notes?: string | null
      painLevel?: number | null
    },
  ): Promise<Evolution> {
    const res = await api.patch(`/patients/${patientId}/evolutions/${id}`, payload)
    return res.data.data
  },

  async deleteEvolution(patientId: string, id: string): Promise<{ success: boolean }> {
    const res = await api.delete(`/patients/${patientId}/evolutions/${id}`)
    return res.data
  },
}

export default evolutionService
