import type { Scan } from './scan'

export type Column = 'id' | 'scan_time' | 'certificate_risk' | 'key_exchange_risk'
const PAGE_SIZE = 25

export function orderedScans(scans: readonly Scan[], column: Column, descending: boolean) {
  return [...scans].sort((a, b) => {
    const diff = column === 'id'
      ? a.id - b.id
      : (a[column]?.trim() || 'Unavailable').localeCompare(
          b[column]?.trim() || 'Unavailable'
        )
    return (descending ? -diff : diff) || b.id - a.id
  })
}

export function scanPage(sorted: readonly Scan[], requested: number) {
  const pages = Math.max(1, Math.ceil(sorted.length / PAGE_SIZE))
  const page = Math.min(pages, Math.max(1, requested))
  const start = (page - 1) * PAGE_SIZE
  const rows = sorted.slice(start, start + PAGE_SIZE)
  return { rows, page, pages, first: rows.length ? start + 1 : 0, last: start + rows.length }
}
