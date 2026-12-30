import type { Scan } from './scan'

export type Domain = { hostname: string, scan_count: number, latest: Scan }
export const filters = ['All', 'Expired', 'Due soon', 'Unknown', 'Later'] as const
export type Filter = typeof filters[number]

function group(status: string): Exclude<Filter, 'All'> {
  switch (status) {
    case 'Expired': return 'Expired'
    case 'Under 24 hours':
    case 'Expiring soon': return 'Due soon'
    case 'Outside warning window': return 'Later'
    default: return 'Unknown'
  }
}

// Validate the data used by the inventory before displaying counts or links.
export function readInventory(data: { count: number, domains: Domain[] }): Domain[] {
  if (!Array.isArray(data?.domains) || data.count !== data.domains.length ||
      !data.domains.every(({ hostname, scan_count, latest }) =>
        typeof hostname === 'string' && hostname.trim() &&
        Number.isInteger(scan_count) && scan_count > 0 &&
        typeof latest?.scan_time === 'string' &&
        typeof latest.expiration_status === 'string' &&
        (latest.days_remaining === null || Number.isInteger(latest.days_remaining)) &&
        [latest.certificate_risk, latest.key_exchange_risk, latest.not_valid_after_utc]
          .every(value => value === null || typeof value === 'string')
      )) throw new Error('Invalid inventory response')
  return data.domains
}

export function summarizeDomains(domains: readonly Domain[]) {
  const counts = { All: domains.length, Expired: 0, 'Due soon': 0, Unknown: 0, Later: 0 }
  const rows = domains.map(domain => {
    const category = group(domain.latest.expiration_status)
    counts[category]++
    const time = Date.parse(domain.latest.not_valid_after_utc ?? '')
    return { domain, category, time: Number.isFinite(time) ? time : Infinity }
  })
  rows.sort((a, b) =>
    filters.indexOf(a.category) - filters.indexOf(b.category) ||
    a.time - b.time || a.domain.hostname.localeCompare(b.domain.hostname)
  )
  return { counts, rows }
}

export function filterDomains(rows: ReturnType<typeof summarizeDomains>['rows'], query: string, filter: Filter) {
  const term = query.trim().toLowerCase()
  return rows.filter(({ domain, category }) =>
    (filter === 'All' || category === filter) && domain.hostname.toLowerCase().includes(term)
  )
}
