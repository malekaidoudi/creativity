import React from 'react'
import { Dialog } from '../ui/dialog'
import { Button } from '../ui/button'
import { AlertTriangle } from 'lucide-react'

interface DeactivateConfirmModalProps {
  isOpen: boolean
  onClose: () => void
  onConfirm: () => Promise<void>
  userName: string
  submitLoading?: boolean
  error?: string | null
}

export const DeactivateConfirmModal = ({
  isOpen,
  onClose,
  onConfirm,
  userName,
  submitLoading,
  error,
}: DeactivateConfirmModalProps) => {
  return (
    <Dialog isOpen={isOpen} onClose={onClose} title="Désactiver le compte ?" className="max-w-sm">
      <div className="space-y-4 pt-2">
        {error && (
          <div className="rounded-lg bg-destructive/10 border border-destructive/20 p-3 text-destructive text-sm flex items-start gap-2">
            <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <div className="flex items-start gap-3 bg-amber-500/10 border border-amber-500/20 text-amber-700 dark:text-amber-400 p-3 rounded-lg text-sm">
          <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5" />
          <p>
            Vous êtes sur le point de désactiver le compte de{' '}
            <strong className="font-semibold">{userName}</strong>. Cet utilisateur ne pourra plus se
            connecter à l'application. Cette action peut être annulée ultérieurement par un
            praticien.
          </p>
        </div>

        <div className="flex justify-end gap-3 pt-4 border-t border-border/50">
          <Button type="button" variant="ghost" onClick={onClose}>
            Annuler
          </Button>
          <Button type="button" variant="destructive" isLoading={submitLoading} onClick={onConfirm}>
            Désactiver
          </Button>
        </div>
      </div>
    </Dialog>
  )
}

export default DeactivateConfirmModal
