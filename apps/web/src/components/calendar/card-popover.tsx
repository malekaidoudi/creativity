import React, { useEffect, useRef } from 'react'
import ReactDOM from 'react-dom'
import { useNavigate } from 'react-router-dom'
import type { Appointment, AppointmentStatus } from '../../types/appointment'
import {
  Info,
  UserCheck,
  Play,
  XCircle,
  Edit,
  Loader2,
  CreditCard,
} from 'lucide-react'

interface CardPopoverProps {
  isOpen: boolean
  onClose: () => void
  appointment: Appointment
  anchorRect: DOMRect | null
  onStatusChange: (status: AppointmentStatus) => Promise<void>
  onEdit: () => void
  onRecordPayment: (appointment: Appointment) => void
  actionLoading?: boolean
}

export const CardPopover = ({
  isOpen,
  onClose,
  appointment,
  anchorRect,
  onStatusChange,
  onEdit,
  onRecordPayment,
  actionLoading = false,
}: CardPopoverProps) => {
  const popoverRef = useRef<HTMLDivElement>(null)
  const navigate = useNavigate()

  useEffect(() => {
    const handleOutsideClick = (e: MouseEvent) => {
      if (popoverRef.current && !popoverRef.current.contains(e.target as Node)) {
        onClose()
      }
    }
    if (isOpen) {
      // Small timeout to prevent immediate closing from the opening click event
      setTimeout(() => {
        document.addEventListener('click', handleOutsideClick)
      }, 50)
    }
    return () => {
      document.removeEventListener('click', handleOutsideClick)
    }
  }, [isOpen, onClose])

  if (!isOpen || !anchorRect) return null

  // Calculate position
  const viewportWidth = window.innerWidth
  const viewportHeight = window.innerHeight
  const popoverWidth = 220
  const popoverHeight = 240

  let top = anchorRect.bottom + window.scrollY + 8
  let left = anchorRect.left + window.scrollX

  // Prevent horizontal overflow
  if (left + popoverWidth > viewportWidth) {
    left = viewportWidth - popoverWidth - 16
  }

  // Prevent vertical overflow (show above card if clipping bottom)
  if (top + popoverHeight > viewportHeight + window.scrollY) {
    top = anchorRect.top + window.scrollY - popoverHeight - 8
  }

  const showConfirm = appointment.status === 'SCHEDULED'
  const showArrived = appointment.status === 'SCHEDULED' || appointment.status === 'CONFIRMED'
  const showStart = appointment.status === 'WAITING'
  const showAbsent =
    appointment.status === 'SCHEDULED' ||
    appointment.status === 'CONFIRMED' ||
    appointment.status === 'WAITING'
  const showCancel = appointment.status !== 'CANCELLED' && appointment.status !== 'PRESENT'

  const handleAction = async (status: AppointmentStatus) => {
    await onStatusChange(status)
    onClose()
  }

  return ReactDOM.createPortal(
    <div
      ref={popoverRef}
      className="absolute z-50 w-[220px] rounded-xl border border-border bg-card p-1.5 shadow-xl animate-in fade-in zoom-in-95 duration-150"
      style={{
        top: `${top}px`,
        left: `${left}px`,
      }}
    >
      <div className="px-2.5 py-1.5 border-b border-border/50 mb-1">
        <h4 className="text-[11px] font-extrabold text-muted-foreground uppercase tracking-wider">
          Actions Rapides
        </h4>
      </div>

      <div className="space-y-0.5">
        {/* View Details */}
        <button
          onClick={() => {
            navigate(`/appointments/${appointment.id}`)
            onClose()
          }}
          className="w-full text-left px-3 py-2 rounded-lg text-xs font-semibold hover:bg-muted text-foreground flex items-center gap-2 transition-all"
        >
          <Info className="h-4 w-4 text-primary shrink-0" />
          Voir les détails
        </button>

        {/* Confirm RDV */}
        {showConfirm && (
          <button
            onClick={() => handleAction('CONFIRMED')}
            disabled={actionLoading}
            className="w-full text-left px-3 py-2 rounded-lg text-xs font-semibold hover:bg-muted text-foreground flex items-center gap-2 transition-all"
          >
            <UserCheck className="h-4 w-4 text-emerald-500 shrink-0" />
            Confirmer le RDV
          </button>
        )}

        {/* Mark Arrived */}
        {showArrived && (
          <button
            onClick={() => handleAction('WAITING')}
            disabled={actionLoading}
            className="w-full text-left px-3 py-2 rounded-lg text-xs font-semibold hover:bg-muted text-foreground flex items-center gap-2 transition-all"
          >
            <UserCheck className="h-4 w-4 text-amber-500 shrink-0" />
            Patient arrivé (Attente)
          </button>
        )}

        {/* Start Session */}
        {showStart && (
          <button
            onClick={() => handleAction('PRESENT')}
            disabled={actionLoading}
            className="w-full text-left px-3 py-2 rounded-lg text-xs font-semibold hover:bg-muted text-foreground flex items-center gap-2 transition-all"
          >
            <Play className="h-4 w-4 text-teal-600 shrink-0" />
            Démarrer la séance
          </button>
        )}

        {/* Mark Absent */}
        {showAbsent && (
          <button
            onClick={() => handleAction('ABSENT')}
            disabled={actionLoading}
            className="w-full text-left px-3 py-2 rounded-lg text-xs font-semibold hover:bg-muted text-rose-500 flex items-center gap-2 transition-all"
          >
            <XCircle className="h-4 w-4 shrink-0" />
            Patient absent
          </button>
        )}

        {/* Edit Details */}
        <button
          onClick={() => {
            onEdit()
            onClose()
          }}
          className="w-full text-left px-3 py-2 rounded-lg text-xs font-semibold hover:bg-muted text-foreground flex items-center gap-2 transition-all"
        >
          <Edit className="h-4 w-4 text-slate-500 shrink-0" />
          Modifier les détails
        </button>

        {/* Record Payment */}
        {appointment.status !== 'CANCELLED' && (
          <button
            onClick={() => {
              onRecordPayment(appointment)
              onClose()
            }}
            disabled={actionLoading}
            className="w-full text-left px-3 py-2 rounded-lg text-xs font-semibold hover:bg-muted text-foreground flex items-center gap-2 transition-all"
          >
            <CreditCard className="h-4 w-4 text-emerald-500 shrink-0" />
            Enregistrer un règlement
          </button>
        )}

        {/* Cancel Appointment */}
        {showCancel && (
          <button
            onClick={() => {
              if (window.confirm('Annuler ce rendez-vous ?')) {
                handleAction('CANCELLED')
              }
            }}
            disabled={actionLoading}
            className="w-full text-left px-3 py-2 rounded-lg text-xs font-semibold hover:bg-muted text-destructive flex items-center gap-2 transition-all border-t border-border/40 mt-1"
          >
            <XCircle className="h-4 w-4 shrink-0" />
            Annuler le rendez-vous
          </button>
        )}
      </div>

      {actionLoading && (
        <div className="absolute inset-0 bg-background/50 flex items-center justify-center rounded-xl">
          <Loader2 className="h-4 w-4 animate-spin text-primary" />
        </div>
      )}
    </div>,
    document.body,
  )
}
export default CardPopover
