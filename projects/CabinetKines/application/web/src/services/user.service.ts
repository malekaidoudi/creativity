import { api } from './api'
import type { User } from '../types/auth'

export interface CreateUserPayload {
  email: string
  firstName: string
  lastName: string
  role: 'PRATICIEN' | 'SECRETAIRE'
  password?: string
}

export interface UpdateUserPayload {
  email?: string
  firstName?: string
  lastName?: string
  role?: 'PRATICIEN' | 'SECRETAIRE'
}

export const userService = {
  async getUsers(): Promise<User[]> {
    const res = await api.get('/cabinet/users')
    return res.data.data
  },

  async createUser(payload: CreateUserPayload): Promise<User> {
    const res = await api.post('/cabinet/users', payload)
    return res.data.data
  },

  async updateUser(id: string, payload: UpdateUserPayload): Promise<User> {
    const res = await api.patch(`/cabinet/users/${id}`, payload)
    return res.data.data
  },

  async deactivateUser(id: string): Promise<User> {
    const res = await api.delete(`/cabinet/users/${id}`)
    return res.data.data
  },
}

export default userService
