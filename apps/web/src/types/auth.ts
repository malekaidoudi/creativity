export type UserRole = 'PRATICIEN' | 'SECRETAIRE'

export interface User {
  id: string
  email: string
  firstName: string
  lastName: string
  role: UserRole
  cabinetId: string
  isActive: boolean
}

export interface AuthResponse {
  accessToken: string
  user: User
}

export interface AuthContextType {
  user: User | null
  accessToken: string | null
  isAuthenticated: boolean
  isLoading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (payload: {
    cabinetName: string
    firstName: string
    lastName: string
    email: string
    password: string
  }) => Promise<void>
  logout: () => Promise<void>
}
