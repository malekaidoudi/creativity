import React, { createContext, useContext, useState, useCallback } from 'react'
import { CheckCircle2, AlertCircle, AlertTriangle, Info, X } from 'lucide-react'

export type ToastType = 'success' | 'error' | 'warning' | 'info'

export interface Toast {
  id: string
  type: ToastType
  message: string
  duration?: number
}

type ToastContextType = {
  toast: (message: string, type?: ToastType, duration?: number) => void
  success: (message: string, duration?: number) => void
  error: (message: string, duration?: number) => void
  warning: (message: string, duration?: number) => void
  info: (message: string, duration?: number) => void
}

const ToastContext = createContext<ToastContextType | undefined>(undefined)

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])

  const removeToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id))
  }, [])

  const toast = useCallback((message: string, type: ToastType = 'info', duration = 4000) => {
    const id = Math.random().toString(36).substring(2, 9)
    setToasts((prev) => [...prev, { id, type, message, duration }])
    setTimeout(() => removeToast(id), duration)
  }, [removeToast])

  const success = useCallback((message: string, duration?: number) => toast(message, 'success', duration), [toast])
  const error = useCallback((message: string, duration?: number) => toast(message, 'error', duration), [toast])
  const warning = useCallback((message: string, duration?: number) => toast(message, 'warning', duration), [toast])
  const info = useCallback((message: string, duration?: number) => toast(message, 'info', duration), [toast])

  const getToastStyles = (type: ToastType) => {
    switch (type) {
      case 'success':
        return 'bg-emerald-50/95 dark:bg-emerald-950/90 border-emerald-200 dark:border-emerald-900/50 text-emerald-800 dark:text-emerald-300 shadow-emerald-500/5'
      case 'error':
        return 'bg-rose-50/95 dark:bg-rose-950/90 border-rose-200 dark:border-rose-900/50 text-rose-800 dark:text-rose-300 shadow-rose-500/5'
      case 'warning':
        return 'bg-amber-50/95 dark:bg-amber-950/90 border-amber-200 dark:border-amber-900/50 text-amber-800 dark:text-amber-300 shadow-amber-500/5'
      case 'info':
      default:
        return 'bg-blue-50/95 dark:bg-blue-950/90 border-blue-200 dark:border-blue-900/50 text-blue-800 dark:text-blue-300 shadow-blue-500/5'
    }
  }

  const getToastIcon = (type: ToastType) => {
    switch (type) {
      case 'success':
        return <CheckCircle2 className="h-5 w-5 text-emerald-500 shrink-0" />
      case 'error':
        return <AlertCircle className="h-5 w-5 text-rose-500 shrink-0" />
      case 'warning':
        return <AlertTriangle className="h-5 w-5 text-amber-500 shrink-0" />
      case 'info':
      default:
        return <Info className="h-5 w-5 text-blue-500 shrink-0" />
    }
  }

  return (
    <ToastContext.Provider value={{ toast, success, error, warning, info }}>
      {children}
      {/* Toast container */}
      <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-3 max-w-md w-full pointer-events-none">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`flex items-start justify-between gap-3 p-4 rounded-xl border backdrop-blur-md shadow-lg pointer-events-auto animate-in fade-in slide-in-from-bottom-5 duration-300 select-none ${getToastStyles(
              t.type,
            )}`}
          >
            <div className="flex gap-3 items-center">
              {getToastIcon(t.type)}
              <p className="text-xs font-bold leading-relaxed">{t.message}</p>
            </div>
            <button
              onClick={() => removeToast(t.id)}
              className="text-muted-foreground hover:text-foreground hover:bg-muted/20 p-1 rounded-lg transition-colors shrink-0"
              aria-label="Fermer"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast() {
  const context = useContext(ToastContext)
  if (context === undefined) {
    throw new Error('useToast must be used within a ToastProvider')
  }
  return context
}
