import { useEffect, useRef, useState } from 'react'
import { LoaderCircle, Plus, ShieldCheck } from 'lucide-react'
import type { useHistory } from '../useHistory'

type Props = { history: ReturnType<typeof useHistory> }

export default function NewAssessment({ history }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const domain = useRef<HTMLSelectElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)
  const [targets, setTargets] = useState<string[]>([])
  const [name, setName] = useState('')
  const [stage, setStage] = useState<'loading' | 'ready' | 'running'>('ready')
  const [error, setError] = useState('')
  const [receipt, setReceipt] = useState<{ hostname: string, scan_id: number } | null>(null)
  const busy = stage !== 'ready'

  useEffect(() => {
    if (stage === 'ready' && dialog.current?.open) domain.current?.focus()
  }, [stage, targets])

  async function open() {
    setTargets([])
    setName('')
    setError('')
    setReceipt(null)
    setStage('loading')
    dialog.current?.showModal()
    try {
      const response = await fetch('/api/assessment-targets', {
        cache: 'no-store', signal: AbortSignal.timeout(8000),
      })
      if (!response.ok) throw new Error()
      const list: string[] = await response.json()
      if (!Array.isArray(list) || !list.every(t => typeof t === 'string')) throw new Error()
      setTargets(list)
      setName(list.includes(history.host) ? history.host : list[0] ?? '')
    } catch {
      setError('Could not load approved domains. Check the FastAPI terminal.')
    } finally {
      setStage('ready')
    }
  }

  async function run() {
    if (busy || !targets.includes(name)) return
    setStage('running')
    setError('')
    try {
      const response = await fetch('/api/assessments', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-QuantumReady': 'dashboard' },
        body: JSON.stringify({ hostname: name }),
        signal: AbortSignal.timeout(45000),
      })
      const data = await response.json()
      if (!response.ok && typeof data.detail === 'string') {
        setError(data.detail)
        return
      }
      if (response.status !== 201 || data.hostname !== name || !Number.isInteger(data.scan_id)) {
        throw new Error()
      }
      setReceipt(data)
      await history.lookup(name)
      dialog.current?.close()
    } catch {
      setError('The result could not be confirmed. Check scan history before retrying.')
    } finally {
      setStage('ready')
    }
  }

  return (
    <>
      <button
        ref={trigger}
        className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-xl bg-accent px-4 text-sm font-semibold text-canvas hover:brightness-110 disabled:opacity-60"
        disabled={busy || history.pending !== null}
        onClick={open}
      >
        <Plus size={17} aria-hidden /> New assessment
      </button>

      <dialog
        ref={dialog}
        onClose={() => { if (!dialog.current?.open) trigger.current?.focus() }}
        aria-labelledby="assessment-title"
        onCancel={event => { if (stage === 'running') event.preventDefault() }}
        className="fixed inset-0 m-auto w-[min(28rem,90vw)] rounded-2xl border border-line bg-card p-4 sm:p-6 text-primary backdrop:bg-black/65"
      >
        <form className="space-y-5" onSubmit={event => { event.preventDefault(); void run() }}>
          <h2 id="assessment-title" className="flex items-center gap-2 text-xl font-bold">
            <ShieldCheck className="text-accent" aria-hidden /> New assessment
          </h2>
          {stage === 'loading' ? (
            <p role="status">Loading approved domains…</p>
          ) : targets.length ? (
            <>
              <label className="block text-sm text-muted">
                Approved domain
                <select
                  ref={domain}
                  className="mt-2 block min-h-11 w-full rounded-lg border border-line bg-sidebar px-3 text-primary"
                  disabled={busy} value={name} onChange={e => { setName(e.target.value); setError('') }}
                >
                  {targets.map(host => <option key={host} value={host}>{host}</option>)}
                </select>
              </label>
              <p className="text-sm text-muted">
                Check the certificate and key exchange over two TLS connections.
                A successful certificate check can be saved even if the second connection fails.
              </p>
            </>
          ) : !error && (
            <div className="space-y-2 text-sm">
              <p>No approved domains configured.</p>
              <p className="wrap-anywhere text-muted">
                Set <code>QUANTUMREADY_DOMAINS</code> in the FastAPI terminal
                to a comma-separated list of hostnames you have permission to assess.
                Restart FastAPI to apply the list.
              </p>
            </div>
          )}
          {error && <p className="wrap-anywhere text-sm text-rose-200" role="alert">{error}</p>}
          <div className="flex flex-col-reverse justify-end gap-3 text-sm sm:flex-row">
            <button type="button" disabled={stage === 'running'} onClick={() => dialog.current?.close()}
              className="min-h-11 cursor-pointer px-3 text-muted disabled:opacity-50">
              {targets.length ? 'Cancel' : 'Close'}
            </button>
            {targets.length > 0 && (
              <button type="submit" disabled={busy}
                className="inline-flex min-h-11 cursor-pointer items-center justify-center gap-2 rounded-xl bg-accent px-4 font-semibold text-canvas disabled:opacity-75">
                {busy && <LoaderCircle size={16} className="animate-spin motion-reduce:animate-none" aria-hidden />}
                {busy ? 'Assessing…' : 'Run assessment'}
              </button>
            )}
          </div>
        </form>
      </dialog>

      {receipt && history.host === receipt.hostname && history.pending === null && (
        <p className="w-full wrap-anywhere text-sm text-hybrid" role="status">
          Saved scan #{receipt.scan_id} for {receipt.hostname}.
          {history.error && ' Refresh to load the saved result.'}
        </p>
      )}
    </>
  )
}
