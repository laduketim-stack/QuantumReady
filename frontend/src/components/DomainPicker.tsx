import { ChevronDown, Globe, LoaderCircle, RefreshCw, Search } from 'lucide-react'
import type { useHistory } from '../useHistory'

export default function DomainPicker({ history }: { history: ReturnType<typeof useHistory> }) {
  const { domains, host, editHost, saved, pending, error, listFailed, lookup } = history
  const busy = pending !== null
  const refresh = saved && saved.hostname === host.trim()
  const Icon = busy ? LoaderCircle : refresh ? RefreshCw : Search
  const noResults = saved && !saved.scans.length
  const empty = !busy && !error && !listFailed && !saved && !domains.length
  const link = 'cursor-pointer font-medium text-accent hover:underline'

  return (
    <div className="min-w-0 space-y-3">
      <form
        role="search"
        aria-label="Saved scans"
        className="grid grid-cols-[minmax(0,1fr)_auto] gap-2 sm:flex sm:items-stretch sm:gap-3"
        onSubmit={event => {
          event.preventDefault()
          if (!busy) void lookup(host)
        }}
      >
        <label className="relative col-span-2 flex min-w-0 flex-1 items-center">
          <Globe size={17} className="pointer-events-none absolute left-4 text-muted" aria-hidden />
          <input
            aria-label="Hostname"
            autoCapitalize="none"
            autoComplete="off"
            spellCheck={false}
            readOnly={busy}
            placeholder="Enter a saved hostname"
            value={host}
            maxLength={253}
            onChange={event => editHost(event.target.value)}
            className="min-h-11 w-full rounded-xl border border-line bg-card py-2.5 pr-3 pl-11 text-sm placeholder:text-muted"
          />
        </label>

        {domains.length > 0 && (
          <label className="relative flex min-w-0 items-center">
            <select
              aria-label="Saved domains"
              value=""
              onChange={event => void lookup(event.target.value)}
              className="min-h-11 w-full cursor-pointer appearance-none rounded-xl border border-line bg-card py-2.5 pr-8 pl-3 text-sm sm:w-44"
            >
              <option value="" disabled>Saved domains</option>
              {domains.map(item => (
                <option value={item.hostname} key={item.hostname}>
                  {item.hostname} · {item.count} {item.count === 1 ? 'scan' : 'scans'}
                </option>
              ))}
            </select>
            <ChevronDown aria-hidden size={16} className="pointer-events-none absolute right-3 text-muted" />
          </label>
        )}

        <button
          disabled={busy}
          className={`flex min-h-11 cursor-pointer items-center justify-center gap-2 rounded-xl bg-accent px-3 text-sm font-semibold text-canvas hover:brightness-110 disabled:cursor-wait sm:px-5 ${!domains.length ? 'col-span-2' : ''}`}
        >
          <Icon aria-hidden size={16} className={busy ? 'animate-spin motion-reduce:animate-none' : ''} />
          {busy ? 'Loading' : refresh ? 'Refresh' : 'View scans'}
        </button>
      </form>

      {listFailed && !busy && (
        <p className="text-sm text-muted">
          Saved domains are unavailable. Enter a hostname or{' '}
          <button className={link} onClick={() => void lookup()}>reload the list</button>.
        </p>
      )}

      {error && (
        <div role="alert" className="rounded-xl border border-rose-300/25 bg-rose-300/5 p-4 text-sm text-rose-200">
          {error.message}{' '}
          {error.retry && <button className={link} onClick={() => void lookup(host)}>Retry</button>}
        </div>
      )}

      <div role="status" className="wrap-anywhere text-sm text-muted">
        {busy && (pending ? `Loading scans for ${pending}…` : 'Loading saved domains…')}
        {!busy && (empty || noResults) && (
          <div className="space-y-2 rounded-2xl border border-line bg-card p-6">
            <p className="text-lg font-semibold text-primary">
              {saved ? `No saved scans for ${saved.hostname}` : 'No saved scans yet'}
            </p>
            <p>Use New assessment on Overview for an approved domain, or reload after a local scan.</p>
            <button className={link} onClick={() => void lookup(saved?.hostname)}>Reload</button>
          </div>
        )}
        {!busy && saved && !noResults && (
          <p>
            {error && 'Still showing '}{saved.hostname} · {saved.scans.length} saved {saved.scans.length === 1 ? 'scan' : 'scans'}
          </p>
        )}
      </div>
    </div>
  )
}
