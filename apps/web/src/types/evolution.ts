export interface Evolution {
  id: string
  patientId: string
  cabinetId: string
  appointmentId?: string | null
  objectives?: string | null
  exercises?: string | null
  notes?: string | null
  painLevel?: number | null
  createdAt: string
  updatedAt: string
}
