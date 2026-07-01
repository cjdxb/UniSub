import type { TokenStatus } from '@/api'

/** Format an ISO datetime to "YYYY-MM-DD HH:mm" (local). */
export function formatDateTime(iso?: string | null): string {
  if (!iso) return ''
  const d = new Date(iso)
  if (isNaN(d.getTime())) return iso
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

/** Format an ISO datetime to "YYYY-MM-DD" (local). */
export function formatDate(iso?: string | null): string {
  if (!iso) return ''
  const d = new Date(iso)
  if (isNaN(d.getTime())) return iso
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

/**
 * Derive token status from expiry. The backend exposes tokenExpiresAt; when an
 * explicit tokenStatus is present we trust it, otherwise compute "soon" within 7 days.
 */
export function tokenStatusOf(expiresAt: string | null, explicit?: TokenStatus): TokenStatus {
  if (explicit) return explicit
  if (!expiresAt) return 'active'
  const exp = new Date(expiresAt).getTime()
  if (isNaN(exp)) return 'active'
  const now = Date.now()
  if (exp <= now) return 'expired'
  if (exp - now <= 7 * 24 * 3600 * 1000) return 'soon'
  return 'active'
}

/** Compute a future ISO date string `days` from now (or null for never). */
export function isoFromDays(days: number | null): string | null {
  if (days === null) return null
  const d = new Date()
  d.setDate(d.getDate() + days)
  return d.toISOString()
}
