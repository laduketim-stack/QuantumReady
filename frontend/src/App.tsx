import { useState } from 'react'
import { ShieldCheck } from 'lucide-react'

type Scan = {
  id: number
  scan_time: string
  certificate_risk: string
  key_exchange_risk: string | null
}

export default function App() {
  const [host, setHost] = useState('cloudflare.com')
  const [scans, setScans] = useState<Scan[]>([])
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)

  async function loadHistory() {
    setScans([])
    setLoading(true)
    setMessage('')

    try {
      const query = new URLSearchParams({
        hostname: host.trim()
      })

      const response = await fetch('/api/history?' + query)

      if (response.status === 422)
        return setMessage('Check the hostname.')

      if (!response.ok)
        throw new Error()

      const data = await response.json()

      setScans(data.scans)
      setMessage(data.hostname + ' · ' + data.count + ' saved scans')

    } catch {
      setMessage('Could not load history. Check the FastAPI terminal.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="mx-auto max-w-4xl p-5 sm:p-10">

      <header className="indigo flex items-center gap-3 rounded-2xl p-7 text-2xl font-bold">
        <ShieldCheck size={30} />
        QuantumReady
      </header>

      <h1 className="mt-10 mb-4 text-3xl font-semibold">
        Scan history
      </h1>

      <form
        className="flex gap-3"
        onSubmit={e => {
          e.preventDefault()
          loadHistory()
        }}
      >
        <input
          className="min-w-0 flex-1 rounded-lg border border-slate-600 bg-slate-900 p-3"
          aria-label="Hostname"
          required
          value={host}
          onChange={e => setHost(e.target.value)}
        />

        <button
          className="cursor-pointer rounded-lg bg-indigo-600 px-5 hover:bg-indigo-500"
          disabled={loading}
        >
          {loading ? 'Loading…' : 'View history'}
        </button>
      </form>

      <p className="my-5 text-slate-300" role="status">
        {message}
      </p>

      {scans.map(scan => (
        <article
          key={scan.id}
          className="mb-3 rounded-xl bg-[#191d31] p-5"
        >
          <h2 className="font-semibold">
            #{scan.id} · {scan.scan_time} UTC
          </h2>

          <p className="mt-2 text-slate-300">
            Certificate · {scan.certificate_risk}
          </p>

          <p className="text-slate-300">
            Key exchange · {scan.key_exchange_risk ?? 'Unavailable'}
          </p>
        </article>
      ))}

    </main>
  )
}