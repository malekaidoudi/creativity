import { api } from './api'
import type { AuthResponse, User } from '../types/auth'

export const authService = {
  async login(email: string, password: string): Promise<AuthResponse> {
    const res = await api.post('/auth/login', { email, password })
    return res.data.data
  },

  async register(payload: {
    cabinetName: string
    firstName: string
    lastName: string
    email: string
    password: string
  }): Promise<AuthResponse> {
    const res = await api.post('/auth/register', payload)
    return res.data.data
  },

  async logout(): Promise<void> {
    await api.post('/auth/logout')
  },

  async refresh(): Promise<AuthResponse> {
    const res = await api.post('/auth/refresh')
    return res.data.data
  },

  async getMe(): Promise<User> {
    const res = await api.get('/auth/me')
    return res.data.data.user
  },
}
export default authService
