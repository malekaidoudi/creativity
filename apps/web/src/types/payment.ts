import { Patient } from './patient'
import { Appointment } from './appointment'

export type PaymentMethod = 'ESPECES' | 'CHEQUE' | 'CNAM'

export interface Payment {
  id: string
  cabinetId: string
  patientId: string
  appointmentId?: string | null
  amount: number
  paymentMethod: PaymentMethod
  isCnam: boolean
  cnamReference?: string | null
  notes?: string | null
  paymentDate: string
  createdAt: string
  patient?: Pick<Patient, 'id' | 'firstName' | 'lastName' | 'phone'>
  appointment?: Pick<Appointment, 'id' | 'startTime' | 'endTime' | 'sessionType'>
}

export interface CreatePaymentPayload {
  patientId: string
  appointmentId?: string
  amount: number
  paymentMethod: PaymentMethod
  isCnam?: boolean
  cnamReference?: string
  notes?: string
  paymentDate?: string
}

export interface UpdatePaymentPayload {
  patientId?: string
  appointmentId?: string | null
  amount?: number
  paymentMethod?: PaymentMethod
  isCnam?: boolean
  cnamReference?: string | null
  notes?: string | null
  paymentDate?: string
}
