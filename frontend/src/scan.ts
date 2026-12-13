// The nullable fields are also present on records from before the migration.
export type Scan = {
  id: number
  scan_time: string
  certificate_risk: string | null
  key_exchange: string | null
  key_exchange_risk: string | null
  tls_version: string | null
  public_key: string | null
  key_size: number | null
  curve: string | null
  signature_algorithm: string | null
  issuer: string | null
  not_valid_before_utc: string | null
  not_valid_after_utc: string | null
  days_remaining: number | null
  expiration_status: string
}

export type HistoryResult = {
  hostname: string
  scans: Scan[]
}

export function keySummary(scan: Scan, includeCurve = true) {
  const parts = [
    scan.public_key?.trim(),
    scan.key_size != null ? `${scan.key_size} bits` : null,
    includeCurve ? scan.curve?.trim() : null,
  ]
  return parts.filter(Boolean).join(' · ') || 'Not recorded'
}

const dateFormat = new Intl.DateTimeFormat('en-US', {
  month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC',
})

// Certificate timestamps must have an explicit offset. Never assume local time.
export function certificateDate(raw: string | null, short = false) {
  if (!raw?.trim()) return 'Not recorded'
  const value = raw.trim()
  if (!/(Z|[+-]\d{2}:?\d{2})$/i.test(value)) return 'Unavailable'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Unavailable'
  const day = dateFormat.format(date)
  return short ? day : `${day} · ${date.toISOString().slice(11, 19)} UTC`
}

// The API determines the status at lookup time. Both "Under 24 hours"
// and "Expired" have zero whole days remaining.
export function expiration(scan: Scan) {
  const status = scan.expiration_status
  const days = scan.days_remaining
  if (status === 'Expired') {
    return { text: status, style: 'bg-rose-300/10 text-rose-300' }
  }
  if (status === 'Under 24 hours') {
    return { text: status, style: 'bg-orange-300/10 text-orange-300' }
  }
  if (days != null && days > 0 &&
      (status === 'Expiring soon' || status === 'Outside warning window')) {
    return {
      text: `${days} ${days === 1 ? 'day' : 'days'} left`,
      style: status === 'Expiring soon'
        ? 'bg-amber-300/10 text-amber-200'
        : 'bg-hybrid/10 text-hybrid',
    }
  }
  return { text: 'Expiration unknown', style: 'bg-muted/10 text-muted' }
}
