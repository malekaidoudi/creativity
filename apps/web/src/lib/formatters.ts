/**
 * Centralized localization formatting helpers for French (CabinetKinés).
 */

/**
 * Formats a currency amount into Tunisian Dinars (TND / DT).
 * Uses French-style space thousands separators and decimal commas.
 * Intelligently hides trailing zeros for whole dinar amounts.
 * - 50 → "50 DT" (no decimals for whole amounts)
 * - 50.5 → "50,500 DT" (3 decimals when millimes present)
 */
export function formatCurrency(
  amount: number | string | null | undefined,
  suffix: 'TND' | 'DT' = 'TND',
): string {
  if (amount === null || amount === undefined) return `0 ${suffix}`
  const num = typeof amount === 'number' ? amount : parseFloat(amount)
  if (isNaN(num)) return `0 ${suffix}`

  // Check if amount has millimes (decimal part)
  const hasMillimes = num % 1 !== 0

  const formatted = new Intl.NumberFormat('fr-FR', {
    minimumFractionDigits: hasMillimes ? 3 : 0,
    maximumFractionDigits: hasMillimes ? 3 : 0,
  }).format(num)

  return `${formatted} ${suffix}`
}

/**
 * Formats a Date object or ISO string to standard French format (dd/MM/yyyy).
 */
export function formatDate(date: Date | string | null | undefined): string {
  if (!date) return 'N/A'
  try {
    const d = typeof date === 'string' ? new Date(date) : date
    if (isNaN(d.getTime())) return 'N/A'
    return d.toLocaleDateString('fr-FR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    })
  } catch {
    return 'N/A'
  }
}

/**
 * Formats a Date object or ISO string to standard French time (HH:mm).
 */
export function formatTime(date: Date | string | null | undefined): string {
  if (!date) return 'N/A'
  try {
    const d = typeof date === 'string' ? new Date(date) : date
    if (isNaN(d.getTime())) return 'N/A'
    return d.toLocaleTimeString('fr-FR', {
      hour: '2-digit',
      minute: '2-digit',
      hour12: false,
    })
  } catch {
    return 'N/A'
  }
}

/**
 * Formats a Date object or ISO string to standard French date and time (dd/MM/yyyy HH:mm).
 */
export function formatDateTime(date: Date | string | null | undefined): string {
  if (!date) return 'N/A'
  try {
    const d = typeof date === 'string' ? new Date(date) : date
    if (isNaN(d.getTime())) return 'N/A'
    return `${formatDate(d)} ${formatTime(d)}`
  } catch {
    return 'N/A'
  }
}

/**
 * Applies French grammatical rules to format plural phrases.
 * In French, a noun is singular for 0 and 1, and plural starting from 2.
 */
export function pluralize(count: number, singular: string, plural: string): string {
  const isPlural = Math.abs(count) >= 2
  return `${count} ${isPlural ? plural : singular}`
}
