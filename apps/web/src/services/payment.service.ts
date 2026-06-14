import { api } from './api'
import type { Payment, CreatePaymentPayload, UpdatePaymentPayload } from '../types/payment'

export const paymentService = {
  async getPayments(params?: {
    patientId?: string
    startDate?: string
    endDate?: string
    paymentMethod?: string
  }): Promise<Payment[]> {
    const res = await api.get('/payments', { params })
    return res.data.data
  },

  async getPayment(id: string): Promise<Payment> {
    const res = await api.get(`/payments/${id}`)
    return res.data.data
  },

  async createPayment(payload: CreatePaymentPayload): Promise<Payment> {
    const res = await api.post('/payments', payload)
    return res.data.data
  },

  async updatePayment(id: string, payload: UpdatePaymentPayload): Promise<Payment> {
    const res = await api.patch(`/payments/${id}`, payload)
    return res.data.data
  },

  async deletePayment(id: string): Promise<{ success: boolean }> {
    const res = await api.delete(`/payments/${id}`)
    return res.data
  },
}

export default paymentService
