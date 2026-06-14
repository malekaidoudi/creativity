import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import type { User, AuthContextType } from '../types/auth'
import { authService } from '../services/auth.service'
import { setAccessToken as setApiAccessToken, registerOnUnauthenticated } from '../services/api'

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [user, setUser] = useState<User | null>(null)
  const [accessToken, setAccessTokenState] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState<boolean>(true)

  const setAccessToken = (token: string | null) => {
    setAccessTokenState(token)
    setApiAccessToken(token)
  }

  useEffect(() => {
    // Register callback for when refresh attempts fail globally
    registerOnUnauthenticated(() => {
      setUser(null)
      setAccessToken(null)
      setIsLoading(false)
    })

    const initAuth = async () => {
      try {
        const data = await authService.refresh()
        setAccessToken(data.accessToken)
        setUser(data.user)
      } catch {
        // Safe to ignore on mount, user is just not logged in
      } finally {
        setIsLoading(false)
      }
    }

    initAuth()
  }, [])

  const login = async (email: string, password: string) => {
    setIsLoading(true)
    try {
      const data = await authService.login(email, password)
      setAccessToken(data.accessToken)
      setUser(data.user)
    } catch (error) {
      setAccessToken(null)
      setUser(null)
      throw error
    } finally {
      setIsLoading(false)
    }
  }

  const register = async (payload: {
    cabinetName: string
    firstName: string
    lastName: string
    email: string
    password: string
  }) => {
    setIsLoading(true)
    try {
      const data = await authService.register(payload)
      setAccessToken(data.accessToken)
      setUser(data.user)
    } catch (error) {
      setAccessToken(null)
      setUser(null)
      throw error
    } finally {
      setIsLoading(false)
    }
  }

  const logout = async () => {
    setIsLoading(true)
    try {
      await authService.logout()
    } catch {
      // Proceed with local logout even if request fails
    } finally {
      setAccessToken(null)
      setUser(null)
      setIsLoading(false)
    }
  }

  const isAuthenticated = !!accessToken

  return (
    <AuthContext.Provider
      value={{
        user,
        accessToken,
        isAuthenticated,
        isLoading,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
