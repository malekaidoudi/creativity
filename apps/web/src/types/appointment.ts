import type { Patient } from './patient'
import type { User } from './auth'

export type AppointmentStatus =
  | 'SCHEDULED'
  | 'CONFIRMED'
  | 'WAITING'
  | 'PRESENT'
  | 'ABSENT'
  | 'CANCELLED'

export interface Appointment {
  id: string
  cabinetId: string
  patientId: string
  practitionerId: string
  startTime: string
  endTime: string
  sessionType: string
  status: AppointmentStatus
  notes: string | null
  recurrenceGroupId: string | null
  createdAt: string
  updatedAt: string
  patient?: Patient
  practitioner?: User
}

export interface CreateAppointmentPayload {
  patientId: string
  practitionerId: string
  startTime: string
  endTime: string
  sessionType: string
  notes?: string
  recurrenceFrequency?: 'weekly' | 'none'
  recurrenceCount?: number
  recurrenceDays?: string[]
}

export interface UpdateAppointmentPayload {
  startTime?: string
  endTime?: string
  sessionType?: string
  status?: AppointmentStatus
  notes?: string | null
}
