import { useState } from 'react'
import { Download, FileText } from 'lucide-react'
import { downloadHistory } from '../csv.mjs'
import { openReport } from '../report'
import type { HistoryResult } from '../scan'

const button = 'inline-flex min-h-11 cursor-pointer items-center justify-center gap-2 rounded-xl border border-line bg-card px-4 text-sm font-semibold text-accent hover:bg-accent/10 focus-visible:outline-2 focus-visible:outline-offset-2'

export default function ExportHistory({ history }: { history: HistoryResult }) {
  const [error, setError] = useState('')
  const [selection, setSelection] = useState<number | null>(null)
  const { hostname, scans } = history
  const selected = scans.find(scan => scan.id === selection) ?? scans[0]
  if (!selected) return null

  function save() {
    try {
      downloadHistory(history)
      setError('')
    } catch {
      setError('Could not create the CSV. Refresh and try again.')
    }
  }

  function preview() {
    try {
      const opened = openReport(history, selected.id)
      setError(opened ? '' : 'Allow pop-ups for this dashboard and try again.')
    } catch {
      setError('Could not prepare this report. Refresh and try again.')
    }
  }

  return (
    <section aria-label="Export saved scans" className="space-y-3">
      <div className="flex flex-wrap items-center gap-3">
        <p className="min-w-0 flex-1 basis-52 wrap-anywhere text-sm text-muted">
          Export {scans.length} {scans.length === 1 ? 'scan' : 'scans'} for {hostname}, newest first.
        </p>
        <button type="button" onClick={save} className={button}>
          <Download size={16} aria-hidden /> Export CSV
        </button>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <label className="flex min-w-0 flex-1 basis-80 flex-wrap items-center gap-2 text-sm text-muted">
          Report scan
          <select
            value={selected.id}
            onChange={event => {
              setSelection(Number(event.target.value))
              setError('')
            }}
            className="min-h-11 min-w-0 max-w-full rounded-xl border border-line bg-card px-3 text-primary"
          >
            {scans.map(scan => (
              <option key={scan.id} value={scan.id}>#{scan.id} · {scan.scan_time} UTC</option>
            ))}
          </select>
        </label>
        <button type="button" onClick={preview} className={button}>
          <FileText size={16} aria-hidden /> PDF preview
          <span className="sr-only"> (opens in a new tab)</span>
        </button>
      </div>
      {error && <p role="alert" className="text-sm text-rose-200">{error}</p>}
    </section>
  )
}
