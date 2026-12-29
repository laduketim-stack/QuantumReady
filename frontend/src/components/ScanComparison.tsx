import { useState } from 'react'
import { ArrowRight, ChevronDown, GitCompareArrows } from 'lucide-react'
import { certificateDate, type Scan } from '../scan'

type Key = keyof Omit<Scan, 'id' | 'scan_time' | 'expiration_status' | 'days_remaining'>

const fields: [Key, string][] = [
  ['certificate_risk', 'Certificate risk'],
  ['public_key', 'Public key'],
  ['key_size', 'Key size'],
  ['curve', 'Curve'],
  ['issuer', 'Issuer'],
  ['signature_algorithm', 'Signature algorithm'],
  ['not_valid_before_utc', 'Valid from'],
  ['not_valid_after_utc', 'Valid until'],
  ['tls_version', 'TLS version'],
  ['key_exchange', 'Negotiated group'],
  ['key_exchange_risk', 'Key exchange risk'],
]

function value(scan: Scan, key: Key) {
  const raw = scan[key]
  if (raw == null || !String(raw).trim()) return null
  if (key === 'key_size') return `${raw} bits`
  if (key === 'not_valid_before_utc' || key === 'not_valid_after_utc') {
    const formatted = certificateDate(String(raw))
    return formatted === 'Unavailable' ? null : formatted
  }
  return String(raw).trim()
}

export default function ScanComparison({ scans }: { scans: Scan[] }) {
  const [pair, setPair] = useState([1, 0])
  const [onlyChanges, setOnlyChanges] = useState(false)

  if (scans.length < 2) return (
    <p className="text-sm text-muted">Save a second scan for this domain to compare results.</p>
  )

  // The API returns newest first. Table sorting never changes this array.
  const earlier = scans[pair[0]]
  const later = scans[pair[1]]
  const rows = fields.map(([key, label]) => {
    const before = value(earlier, key)
    const after = value(later, key)
    const missing = before === null || after === null
    return { key, label, before, after, missing, changed: !missing && before !== after }
  })
  const changes = rows.filter(row => row.changed).length
  const missing = rows.filter(row => row.missing).length

  function selectScan(slot: number, index: number) {
    const other = pair[1 - slot]
    setPair([Math.max(index, other), Math.min(index, other)])
    setOnlyChanges(false)
  }

  return (
    <details className="group rounded-2xl border border-line bg-card">
      <summary className="grid min-h-14 cursor-pointer list-none grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-2 px-4 py-4 text-sm sm:flex sm:flex-wrap sm:px-5 [&::-webkit-details-marker]:hidden">
        <span className="inline-flex items-center gap-2 font-semibold">
          <GitCompareArrows size={18} aria-hidden className="text-accent" />
          Compare scans
        </span>
        <span className="col-span-2 row-start-2 flex min-w-0 flex-wrap items-center justify-between gap-2 sm:ml-auto sm:gap-3">
          <span className="inline-flex min-w-0 items-center gap-2 wrap-anywhere text-muted">
            <span>#{earlier.id}</span>
            <ArrowRight aria-hidden size={14} className="shrink-0" />
            <span className="sr-only">to</span>
            <span>#{later.id}</span>
          </span>
          <span className="rounded-full bg-accent/10 px-3 py-1 text-xs font-medium text-accent">
            {changes ? `${changes} ${changes === 1 ? 'change' : 'changes'}` : 'No confirmed changes'}
          </span>
        </span>
        <ChevronDown aria-hidden size={16} className="col-start-2 row-start-1 justify-self-end text-muted group-open:rotate-180" />
      </summary>

      <div className="space-y-4 border-t border-line p-4 sm:p-5">
        <div className="grid gap-3 sm:grid-cols-2">
          {['Earlier scan', 'Later scan'].map((label, slot) => (
            <label key={label} className="min-w-0 text-sm text-muted">
              {label}
              <select
                value={pair[slot]}
                onChange={event => selectScan(slot, Number(event.target.value))}
                className="mt-1.5 block min-h-11 w-full cursor-pointer rounded-lg border border-line bg-sidebar px-2 text-sm text-primary"
              >
                {scans.map((scan, index) => (
                  <option key={scan.id} value={index} disabled={index === pair[1 - slot]}>
                    #{scan.id} · {scan.scan_time} UTC
                  </option>
                ))}
              </select>
            </label>
          ))}
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
          <p role="status" className="text-muted">
            {changes} changed · {rows.length - missing - changes} unchanged · {missing} incomplete
          </p>
          <label className="inline-flex min-h-11 cursor-pointer items-center gap-2">
            <input type="checkbox" checked={onlyChanges} className="size-4 accent-accent"
              onChange={event => setOnlyChanges(event.target.checked)} />
            Changes only
          </label>
        </div>
        {onlyChanges && !changes ? (
          <p className="text-sm">No differences in fields recorded by both scans.</p>
        ) : (
          <dl className="divide-y divide-line rounded-xl border border-line bg-sidebar text-sm">
            {rows.filter(row => !onlyChanges || row.changed).map(row => (
              <div key={row.key} className={`grid grid-cols-2 gap-2 px-4 py-3 md:grid-cols-3 ${row.changed ? 'bg-accent/5' : ''}`}>
                <dt className="col-span-2 text-muted md:col-span-1">
                  {row.label}
                  {row.changed && <span className="ml-2 text-xs font-semibold text-accent">Changed</span>}
                </dt>
                <dd className="min-w-0 wrap-anywhere">
                  <span className="text-xs text-muted">#{earlier.id} · </span>
                  {row.before ?? <span className="text-muted">Not recorded</span>}
                </dd>
                <dd className={`min-w-0 wrap-anywhere ${row.changed ? 'font-medium text-accent' : ''}`}>
                  <span className="text-xs text-muted">#{later.id} · </span>
                  {row.after ?? <span className="text-muted">Not recorded</span>}
                </dd>
              </div>
            ))}
          </dl>
        )}
        <p className="text-xs text-muted">
          Incomplete fields lack a value in one or both scans. Only recorded differences count as changes.
        </p>
      </div>
    </details>
  )
}
