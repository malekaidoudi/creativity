export interface Patient {
  id: string
  cabinetId: string
  firstName: string
  lastName: string
  birthDate?: string | null
  phone?: string | null
  email?: string | null
  address?: string | null
  profession?: string | null
  cnamNumber?: string | null
  cnamFiliere?: string | null
  cnamCeiling?: number | null
  anamnesis?: string | null
  initialEvaluation?: {
    painScale?: number
    mobility?: string
    [key: string]: unknown
  } | null
  createdAt: string
  updatedAt: string
}

export interface PaginatedPatientsResponse {
  success: boolean
  data: Patient[]
  meta: {
    total: number
    page: number
    limit: number
    totalPages: number
  }
}
