import React from 'react'
import type { LucideIcon } from 'lucide-react'
import { Button } from '../ui/button'
import { cn } from '../../lib/utils'

interface EmptyStateProps {
  icon: LucideIcon
  title: string
  description: string
  actionLabel?: string
  onAction?: () => void
  className?: string
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  actionLabel,
  onAction,
  className,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        'border border-dashed border-border rounded-2xl p-16 flex flex-col items-center justify-center text-center gap-3 bg-card/30 dark:bg-slate-900/10 backdrop-blur-sm select-none',
        className,
      )}
    >
      <div className="h-12 w-12 rounded-xl bg-muted/65 dark:bg-slate-800/60 flex items-center justify-center text-muted-foreground shadow-sm">
        <Icon className="h-6 w-6" />
      </div>
      <h3 className="font-extrabold text-lg text-foreground mt-2">{title}</h3>
      <p className="text-xs text-muted-foreground max-w-sm leading-relaxed">
        {description}
      </p>
      {actionLabel && onAction && (
        <Button variant="outline" size="sm" onClick={onAction} className="mt-2 border-border/80">
          {actionLabel}
        </Button>
      )}
    </div>
  )
}

export default EmptyState
