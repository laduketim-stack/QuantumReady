import { useEffect, useMemo, useState } from 'react'
import { ArrowRight, RefreshCw, Search } from 'lucide-react'
import { certificateDate, expiration } from '../scan'
import { filterDomains, filters, readInventory, summarizeDomains, type Domain, type Filter } from '../inventory.mts'
import RiskLabel from './RiskLabel'

const colors = {
  All: 'text-accent', Expired: 'text-rose-300', 'Due soon': 'text-amber-200',
  Unknown: 'text-muted', Later: 'text-hybrid',
}

export default function Inventory({ onOpen }: { onOpen: (hostname: string) => void }) {
  const [data, setData] = useState<Domain[] | 'loading' | 'error'>('loading')
  const [version, setVersion] = useState(0)
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState<Filter>('All')

  useEffect(() => {
    const request = new AbortController()
    async function load() {
      try {
        const signal = AbortSignal.any([request.signal, AbortSignal.timeout(10000)])
        const response = await fetch('/api/inventory', { signal, cache: 'no-store' })
        if (!response.ok) throw new Error()
        const domains = readInventory(await response.json())
        if (!request.signal.aborted) setData(domains)
      } catch {
        if (!request.signal.aborted) setData('error')
      }
    }
    void load()
    return () => request.abort()
  }, [version])

  const { rows, counts } = useMemo(() => summarizeDomains(Array.isArray(data) ? data : []), [data])
  const visible = filterDomains(rows, query, filter)
  return (
    <section aria-label="Saved domains" className="space-y-5 text-sm">
      <div className="flex flex-wrap items-center gap-3">
        <p className="min-w-48 flex-1 text-muted">
          Latest saved scan per domain. Refresh recalculates expiration without running a scan.
        </p>
        <button
          disabled={data === 'loading'}
          onClick={() => { setData('loading'); setVersion(v => v + 1) }}
          className="flex min-h-11 cursor-pointer items-center gap-2 rounded-xl bg-accent px-4 font-semibold text-canvas disabled:cursor-wait"
        >
          <RefreshCw size={16} aria-hidden className={data === 'loading' ? 'animate-spin motion-reduce:animate-none' : ''} />
          Refresh
        </button>
      </div>
      {data === 'loading' ? (
        <p role="status">Loading saved domains…</p>
      ) : data === 'error' ? (
        <p role="alert" className="text-rose-200">Could not load saved domains. Check the local API and refresh.</p>
      ) : !rows.length ? (
        <div role="status" className="rounded-2xl border border-line bg-card p-5">
          <h2 className="text-lg font-semibold">No saved scans yet</h2>
          <p className="mt-1 text-muted">Run a new assessment on Overview to add a domain.</p>
        </div>
      ) : (
        <>
          <div>
            <h2 className="text-lg font-semibold">Certificate expiration</h2>
            <p className="mt-1 text-muted">Due soon includes the next 30 days. Select a count to filter the list.</p>
          </div>
          <div role="group" aria-label="Filter by expiration" className="grid grid-cols-2 gap-2 sm:grid-cols-5">
            {filters.map(label => (
              <button key={label} aria-pressed={filter === label} onClick={() => setFilter(label)}
                className="cursor-pointer rounded-xl border border-line bg-card px-3 py-2 text-left hover:border-accent aria-pressed:border-accent aria-pressed:bg-accent/10 first:max-sm:col-span-2">
                {label}
                <span className={`block text-2xl font-semibold tabular-nums ${colors[label]}`}>{counts[label]}</span>
              </button>
            ))}
          </div>
          <label className="relative flex items-center">
            <Search size={16} aria-hidden className="pointer-events-none absolute left-4 text-muted" />
            <input type="search" aria-label="Filter by hostname" placeholder="Filter by hostname"
              autoCapitalize="none" autoComplete="off" spellCheck={false}
              value={query} onChange={event => setQuery(event.target.value)}
              className="min-h-11 w-full rounded-xl border border-line bg-card pr-3 pl-11 placeholder:text-muted" />
          </label>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p role="status" className="text-muted">
              {visible.length ? `Showing ${visible.length} of ${rows.length} ${rows.length === 1 ? 'domain' : 'domains'}` : 'No matching domains.'}
            </p>
            {(query || filter !== 'All') && (
              <button className="min-h-11 cursor-pointer text-accent hover:underline"
                onClick={() => { setQuery(''); setFilter('All') }}>Clear filters</button>
            )}
          </div>
          {visible.length > 0 && (
            <ul className="divide-y divide-line rounded-2xl border border-line bg-card">
              {visible.map(({ domain: { hostname, latest, scan_count } }) => {
                const badge = expiration(latest)
                return (
                  <li key={hostname} className="grid items-center gap-4 p-4 wrap-anywhere sm:grid-cols-2 xl:grid-cols-[1.4fr_1fr_1fr_1fr_auto]">
                    <div>
                      <h3 className="font-semibold">{hostname}</h3>
                      <p className="text-xs text-muted">{scan_count} {scan_count === 1 ? 'scan' : 'scans'} · Latest {latest.scan_time} UTC</p>
                    </div>
                    <div>
                      <span className={`inline-block rounded-full px-2 py-1 text-xs font-semibold ${badge.style}`}>{badge.text}</span>
                      <p className="mt-1 text-xs text-muted">Expiry · {certificateDate(latest.not_valid_after_utc, true)}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted">Certificate risk</p>
                      <RiskLabel value={latest.certificate_risk} />
                    </div>
                    <div>
                      <p className="text-xs text-muted">Key exchange risk</p>
                      <RiskLabel value={latest.key_exchange_risk} />
                    </div>
                    <button aria-label={`Open ${hostname}`} onClick={() => onOpen(hostname)}
                      className="flex min-h-11 cursor-pointer items-center justify-center gap-2 rounded-lg bg-accent/10 px-3 text-accent hover:bg-accent/20 sm:max-xl:col-span-2">
                      Open <ArrowRight size={16} aria-hidden />
                    </button>
                  </li>
                )
              })}
            </ul>
          )}
        </>
      )}
    </section>
  )
}
