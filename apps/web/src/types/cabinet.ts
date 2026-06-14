export interface SessionType {
  name: string
  duration: number
  price: number
}

export interface Cabinet {
  id: string
  name: string
  address?: string | null
  logoUrl?: string | null
  phone?: string | null
  email?: string | null
  openingHours?: Record<string, string> | null
  sessionTypes?: SessionType[] | null
}
