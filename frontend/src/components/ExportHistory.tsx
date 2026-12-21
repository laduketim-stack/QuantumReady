import { useState } from 'react'
import { Download } from 'lucide-react'
import { downloadHistory } from '../csv.mjs'
import type { HistoryResult } from '../scan'

export default function ExportHistory({ history }: { history: HistoryResult }) {
  const [failed, setFailed] = useState(false)
  const count = history.scans.length

  function save() {
    try {
      downloadHistory(history)
      setFailed(false)
    } catch {
      setFailed(true)
    }
  }

  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <p className="min-w-0 flex-1 basis-52 wrap-anywhere text-sm text-muted">
        Export {count} {count === 1 ? 'scan' : 'scans'} for {history.hostname}, newest first.
      </p>
      <button
        type="button"
        onClick={save}
        className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-xl border border-line bg-card px-4 text-sm font-semibold text-accent hover:bg-accent/10 focus-visible:outline-2 focus-visible:outline-offset-2"
      >
        <Download size={16} aria-hidden /> Export CSV
      </button>
      {failed && <p role="alert" className="w-full text-sm text-rose-200">Could not create the CSV. Refresh and try again.</p>}
    </div>
  )
}
