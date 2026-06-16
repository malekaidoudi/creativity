import React from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../../providers/auth-provider'
import type { UserRole } from '../../types/auth'
import { Activity } from 'lucide-react'

interface ProtectedRouteProps {
  children: React.ReactNode
  allowedRoles?: UserRole[]
}

export const ProtectedRoute = ({ children, allowedRoles }: ProtectedRouteProps) => {
  const { isAuthenticated, isLoading, user } = useAuth()
  const location = useLocation()

  if (isLoading) {
    return (
      <div className="min-h-screen bg-background text-foreground flex flex-col items-center justify-center relative overflow-hidden">
        {/* Background gradient */}
        <div className="absolute inset-0 -z-10 h-full w-full bg-white dark:bg-slate-950 bg-[radial-gradient(#e2e8f0_1px,transparent_1px)] dark:bg-[radial-gradient(#1e293b_1px,transparent_1px)] [background-size:16px_16px]"></div>

        {/* Glassmorphic spinner card */}
        <div className="flex flex-col items-center gap-4 p-8 rounded-2xl bg-card/60 dark:bg-slate-900/60 backdrop-blur-md border border-border shadow-xl animate-pulse">
          <div className="relative flex h-12 w-12 items-center justify-center rounded-xl bg-primary text-primary-foreground animate-spin">
            <Activity className="h-6 w-6" />
          </div>
          <p className="text-sm font-semibold tracking-wide text-primary">
            Chargement de votre session...
          </p>
        </div>
      </div>
    )
  }

  if (!isAuthenticated) {
    // Save attempted path to redirect back after successful login
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  if (allowedRoles && user && !allowedRoles.includes(user.role)) {
    // Redirect to home/dashboard if role is unauthorized
    return <Navigate to="/" replace />
  }

  return <>{children}</>
}

export default ProtectedRoute
