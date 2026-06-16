import React from 'react'
import { cn } from '../../lib/utils'

export interface BadgeProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: 'default' | 'secondary' | 'success' | 'warning' | 'destructive' | 'outline'
}

export const Badge = ({ className, variant = 'default', ...props }: BadgeProps) => {
  const baseStyles =
    'inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold border transition-colors select-none'

  const variants = {
    default: 'border-transparent bg-primary text-primary-foreground hover:bg-primary/80',
    secondary: 'border-transparent bg-secondary text-secondary-foreground hover:bg-secondary/80',
    success:
      'border-transparent bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20',
    warning:
      'border-transparent bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20',
    destructive: 'border-transparent bg-destructive/10 text-destructive border-destructive/20',
    outline: 'text-foreground border-border hover:bg-accent hover:text-accent-foreground',
  }

  return <div className={cn(baseStyles, variants[variant], className)} {...props} />
}

export default Badge
