import { useMemo, useState } from 'react'
import { ChartBar, ChevronDown } from 'lucide-react'
import { summarizeHistory, type Bucket } from '../historyAnalytics.mjs'
import type { HistoryResult } from '../scan'

const colors: Record<Bucket['label'], string> = {
  Vulnerable: 'bg-vulnerable',
  'Quantum-vulnerable': 'bg-vulnerable',
  'Hybrid post-quantum': 'bg-hybrid',
  'Post-quantum': 'bg-accent',
  Unknown: 'bg-muted',
  'Not recorded': 'bg-slate-500',
}

function Distribution({ title, buckets, total }: {
  title: string
  buckets: Bucket[]
  total: number
}) {
  return (
    <figure className="min-w-0 space-y-3">
      <figcaption className="font-semibold">{title}</figcaption>
      <dl className="space-y-3">
        {buckets.map(({ label, count }) => (
          <div key={label} className="flex flex-wrap items-baseline justify-between gap-2">
            <dt className="text-muted">{label}</dt>
            <dd className="tabular-nums">{count} of {total}</dd>
            <dd aria-hidden className="h-2 w-full rounded-full bg-line">
              <div className={`h-full rounded-full ${colors[label]}`} style={{ width: `${100 * count / total}%` }} />
            </dd>
          </div>
        ))}
      </dl>
    </figure>
  )
}

export default function HistoryAnalytics({ history, preview }: {
  history: HistoryResult
  preview: boolean
}) {
  const [recent, setRecent] = useState(false)
  const { hostname, scans } = history
  const summary = useMemo(() => summarizeHistory(scans, recent), [scans, recent])
  const { first, last, total } = summary
  if (!total) return null

  return (
    <details className="group rounded-2xl border border-line bg-card text-sm">
      <summary className="flex min-h-14 cursor-pointer list-none items-center gap-2 rounded-2xl px-4 py-3 font-semibold sm:px-5 [&::-webkit-details-marker]:hidden">
        <ChartBar size={18} aria-hidden className="shrink-0 text-accent" />
        {preview ? 'Example scan breakdown' : 'Scan breakdown'}
        <ChevronDown aria-hidden size={16} className="ml-auto shrink-0 text-muted group-open:rotate-180" />
      </summary>
      <div className="space-y-5 border-t border-line p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p role="status" className="min-w-0 wrap-anywhere">
            {hostname} · {total} {preview ? 'example' : 'saved'} {total === 1 ? 'scan' : 'scans'}
            <span className="mt-1 block text-xs text-muted">
              {first === last ? first : `${first} to ${last}`} UTC
            </span>
          </p>
          {scans.length > 10 && (
            <label className="flex flex-wrap items-center gap-2 text-muted">
              Include
              <select
                className="min-h-11 cursor-pointer rounded-lg border border-line bg-sidebar px-3 text-primary"
                value={recent ? 'recent' : 'all'}
                onChange={event => setRecent(event.target.value === 'recent')}
              >
                <option value="all">All scans</option>
                <option value="recent">Latest 10 scans</option>
              </select>
            </label>
          )}
        </div>
        <div className="grid gap-6 md:grid-cols-2">
          <Distribution title="Certificate risk" buckets={summary.certificates} total={total} />
          <Distribution title="Key exchange risk" buckets={summary.exchanges} total={total} />
        </div>
        <p className="text-xs leading-relaxed text-muted">
          Each scan counts once in each chart. Repeated scans can cover the same certificate.
          Unknown means the risk could not be classified. Not recorded means the risk field is empty.
        </p>
      </div>
    </details>
  )
}
