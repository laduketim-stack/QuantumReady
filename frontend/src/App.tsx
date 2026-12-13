import { useState } from 'react'
import Sidebar, { type Page } from './components/Sidebar'
import ScanBanner from './components/ScanBanner'
import RiskCard, { type Topic } from './components/RiskCard'

type Scan = {
  id: number
  scan_time: string
  certificate_risk: string | null
  key_exchange: string | null
  key_exchange_risk: string | null
}

type HistoryResult = {
  hostname: string
  scans: Scan[]
}

export default function App() {
  const [page, setPage] = useState<Page>('Overview')
  const [topic, setTopic] = useState<Topic | null>(null)
  const [host, setHost] = useState('cloudflare.com')
  const [result, setResult] = useState<HistoryResult | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const overview = page === 'Overview'
  const scans = result?.scans ?? []
  const latest = scans[0]
  const rows = overview ? scans.slice(0, 3) : scans

  function navigate(next: Page, subject: Topic | null = null) {
    setTopic(subject)
    setPage(next)
  }

  function showGuide(subject: Topic) {
    navigate('Guidance', subject)
  }

  async function loadHistory() {
    setResult(null)
    setError('')
    setLoading(true)

    try {
      const query = new URLSearchParams({
        hostname: host.trim(),
      })

      const response = await fetch('/api/history?' + query)

      if (response.status === 422) {
        setError('Check the hostname.')
        return
      }

      if (!response.ok) throw new Error()

      setResult(await response.json())

    } catch {
      setError('Could not load history. Check the FastAPI terminal.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen md:flex">

      <Sidebar page={page} onNavigate={navigate} />

      <main className="mx-auto min-w-0 max-w-6xl flex-1 space-y-6 p-5 sm:p-8 lg:p-12">

        <h1 className="text-3xl font-bold tracking-tight">
          {page}
        </h1>

        {/* Guidance page */}

        {page === 'Guidance' ? (
          <>
            {(!topic || topic === 'Certificate') && (
              <section className="space-y-3 rounded-2xl border border-line bg-card p-6">

                <h2 className="text-xl font-semibold">
                  Certificate risk
                </h2>

                <p>
                  QuantumReady rates the certificate’s public key
                  separately from the key exchange. “Vulnerable”
                  refers to quantum risk.
                </p>

                <p className="text-muted">
                  Check the certificate’s key type and size in the
                  original scan before deciding what needs to change.
                </p>

              </section>
            )}

            {(!topic || topic === 'Key exchange') && (
              <section className="space-y-3 rounded-2xl border border-line bg-card p-6">

                <h2 className="text-xl font-semibold">
                  Key exchange and client coverage
                </h2>

                <p>
                  The group shown on the card belongs to one saved
                  TLS connection. Other clients may negotiate
                  a different group.
                </p>

                <p className="text-muted">
                  Compare the group recorded for each client you
                  support. Repeated results from one client only
                  describe that client.
                </p>

              </section>
            )}

            <button
              className="cursor-pointer text-accent"
              onClick={() => navigate('Overview')}
            >
              ← Back to overview
            </button>
          </>
        ) : (
          <>
            {/* Domain search */}

            {(!overview || !latest) && (
              <form
                className="flex gap-3"
                onSubmit={e => {
                  e.preventDefault()
                  loadHistory()
                }}
              >
                <input
                  aria-label="Hostname"
                  required
                  value={host}
                  onChange={e => setHost(e.target.value)}
                  className="min-w-0 flex-1 rounded-lg border border-line bg-card p-3"
                />

                <button
                  disabled={loading}
                  className="cursor-pointer rounded-lg bg-accent px-4 font-semibold text-canvas"
                >
                  {loading
                    ? 'Loading…'
                    : overview
                      ? 'View latest'
                      : 'View history'}
                </button>
              </form>
            )}

            {/* Search status */}

            <p role="status" className="wrap-anywhere text-muted">
              {error || (result
                ? `${result.hostname} · ${scans.length} saved ${scans.length === 1 ? 'scan' : 'scans'}`
                : loading
                  ? 'Loading history…'
                  : 'Enter a domain to view saved scans.')}
            </p>

            {overview && result && latest && (
              <>
                {/* Latest scan banner */}

                <ScanBanner
                  hostname={result.hostname}
                  scan={latest}
                />

                {/* Risk assessment cards */}

                <div className="grid gap-4 lg:grid-cols-2">

                  <RiskCard
                    topic="Certificate"
                    risk={latest.certificate_risk}
                    detail="Server certificate public key"
                    onGuide={showGuide}
                  />

                  <RiskCard
                    topic="Key exchange"
                    risk={latest.key_exchange_risk}
                    detail={latest.key_exchange?.trim() || 'Group unavailable'}
                    onGuide={showGuide}
                  />

                </div>

                {/* Recent scans heading */}

                <div className="flex items-center justify-between">

                  <h2 className="text-lg font-semibold">
                    Recent scans
                  </h2>

                  <button
                    className="cursor-pointer text-accent"
                    onClick={() => navigate('Scan history')}
                  >
                    View history →
                  </button>

                </div>
              </>
            )}

            {/* Scan results */}

            {rows.length > 0 && (
              <ul className="divide-y divide-line rounded-2xl border border-line bg-card">

                {rows.map(scan => (
                  <li
                    key={scan.id}
                    className="grid gap-2 p-5 text-sm lg:grid-cols-[2fr_1fr_1.5fr]"
                  >

                    <strong>
                      #{scan.id} · {scan.scan_time} UTC
                    </strong>

                    <span>
                      Certificate · {scan.certificate_risk?.trim() || 'Unavailable'}
                    </span>

                    <span>
                      Key exchange · {scan.key_exchange_risk?.trim() || 'Unavailable'}
                    </span>

                  </li>
                ))}

              </ul>
            )}
          </>
        )}

      </main>
    </div>
  )
}