import { api } from './api'
import type { Patient, PaginatedPatientsResponse } from '../types/patient'

export const patientService = {
  async getPatients(params?: {
    search?: string
    isCnam?: boolean
    page?: number
    limit?: number
  }): Promise<PaginatedPatientsResponse> {
    const res = await api.get('/patients', { params })
    return res.data
  },

  async getPatient(id: string): Promise<Patient> {
    const res = await api.get(`/patients/${id}`)
    return res.data.data
  },

  async createPatient(payload: Omit<Patient, 'id' | 'cabinetId' | 'createdAt' | 'updatedAt'>): Promise<Patient> {
    const res = await api.post('/patients', payload)
    return res.data.data
  },

  async updatePatient(id: string, payload: Partial<Patient>): Promise<Patient> {
    const res = await api.patch(`/patients/${id}`, payload)
    return res.data.data
  },

  async deletePatient(id: string): Promise<{ success: boolean }> {
    const res = await api.delete(`/patients/${id}`)
    return res.data
  },
}

export default patientService
