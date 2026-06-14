import { api } from './api'
import type {
  Appointment,
  CreateAppointmentPayload,
  UpdateAppointmentPayload,
} from '../types/appointment'

export const appointmentService = {
  async getAppointments(params?: {
    startDate?: string
    endDate?: string
    patientId?: string
    practitionerId?: string
    recurrenceGroupId?: string
  }): Promise<Appointment[]> {
    const res = await api.get('/appointments', { params })
    return res.data.data
  },

  async getAppointment(id: string): Promise<Appointment> {
    const res = await api.get(`/appointments/${id}`)
    return res.data.data
  },

  async createAppointment(payload: CreateAppointmentPayload): Promise<{
    success: boolean
    count: number
    data: Appointment[]
  }> {
    const res = await api.post('/appointments', payload)
    return res.data
  },

  async updateAppointment(
    id: string,
    payload: UpdateAppointmentPayload,
    params?: { changeSeries?: boolean },
  ): Promise<Appointment> {
    const res = await api.patch(`/appointments/${id}`, payload, { params })
    return res.data.data
  },

  async deleteAppointment(id: string, params?: { changeSeries?: boolean }): Promise<{ success: boolean }> {
    const res = await api.delete(`/appointments/${id}`, { params })
    return res.data
  },
}

export default appointmentService
