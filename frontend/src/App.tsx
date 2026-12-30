import { useState } from 'react'
import Sidebar, { type Page } from './components/Sidebar'
import ScanBanner from './components/ScanBanner'
import RiskCard, { type Topic } from './components/RiskCard'
import ScanTable from './components/ScanTable'
import { CertificateBar } from './components/ScanDetails'
import { keySummary } from './scan'
import { useHistory } from './useHistory'
import NewAssessment from './components/NewAssessment'
import Inventory from './components/Inventory'
import DomainPicker from './components/DomainPicker'
import ExportHistory from './components/ExportHistory'
import HistoryAnalytics from './components/HistoryAnalytics'
import ScanComparison from './components/ScanComparison'
import { exampleHistory, scenarios } from './preview'

export default function App() {
  const [page, setPage] = useState<Page>('Overview')
  const [topic, setTopic] = useState<Topic | null>(null)
  const history = useHistory()
  const [scenario, setScenario] = useState('')
  const inventory = page === 'Saved domains'
  const preview = import.meta.env.DEV && !inventory && scenario ? exampleHistory(scenario) : null
  const result = preview ?? (history.pending === null ? history.saved : null)
  const resultKey = preview ? 'example-' + scenario : 'saved-' + result?.hostname

  const overview = page === 'Overview'
  const scans = result?.scans ?? []
  const latest = scans[0]

  function navigate(next: Page, subject: Topic | null = null) {
    if (next === 'Saved domains') setScenario('')
    setTopic(subject)
    setPage(next)
    window.scrollTo(0, 0)
  }

  function showGuide(subject: Topic) {
    navigate('Guidance', subject)
  }

  return (
    <div className="min-h-screen lg:flex">

      <Sidebar page={page} onNavigate={navigate} />

      <main className="
        mx-auto min-w-0 max-w-6xl flex-1
        space-y-6 p-5 sm:p-8 lg:p-12
      ">

        <div className="flex flex-wrap items-center gap-3">
          <h1 className="mr-auto text-3xl font-bold tracking-tight">{page}</h1>

          {import.meta.env.DEV && !inventory && (
            <label className="flex flex-wrap items-center gap-2 text-sm text-muted">
              Preview data
              <select
                value={scenario}
                onChange={e => setScenario(e.target.value)}
                className="cursor-pointer rounded-lg border border-line bg-card p-2 text-primary"
              >
                <option value="">Saved scans</option>
                {scenarios.map(([id, label]) => (
                  <option key={id} value={id}>Example · {label}</option>
                ))}
              </select>
            </label>
          )}
          {overview && !preview && <NewAssessment history={history} />}
        </div>

        {import.meta.env.DEV && preview && (
          <p className="rounded-lg bg-accent/10 px-4 py-3 text-sm text-accent">
            Fictional data as of Dec 13, 2026 at 12:00 UTC. Choose Saved scans to return to your history.
          </p>
        )}

        {inventory ? (
          <Inventory onOpen={hostname => {
            void history.lookup(hostname)
            navigate('Scan history')
          }} />
        ) : page === 'Guidance' ? (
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
            {preview ? (
              <p className="text-sm text-muted">
                {preview.hostname} · {scans.length} example {scans.length === 1 ? 'scan' : 'scans'}
              </p>
            ) : (
              <DomainPicker history={history} />
            )}

            {!overview && !preview && result && scans.length > 0 &&
              !history.error && history.host.trim() === result.hostname && (
                <ExportHistory key={'export-' + resultKey} history={result} />
              )}

            {!overview && result && scans.length > 0 &&
              (preview || (!history.error && history.host.trim() === result.hostname)) && (
                <HistoryAnalytics key={'analytics-' + resultKey} history={result} preview={!!preview} />
              )}

            {!overview && scans.length > 0 && (
              <ScanComparison key={resultKey} scans={scans} />
            )}

            {/* Overview dashboard */}

            {overview && result && latest && (
              <>
                <ScanBanner
                  hostname={result.hostname}
                  scan={latest}
                />

                {/* Responsive risk assessment cards */}

                <div className="grid gap-4 md:grid-cols-2">

                  <RiskCard
                    topic="Certificate"
                    risk={latest.certificate_risk}
                    detail={keySummary(latest)}
                    onGuide={showGuide}
                  />

                  <RiskCard
                    topic="Key exchange"
                    risk={latest.key_exchange_risk}
                    detail={latest.key_exchange?.trim() || 'Group unavailable'}
                    onGuide={showGuide}
                  />

                </div>

                <CertificateBar
                  key={resultKey}
                  hostname={result.hostname}
                  scan={latest}
                />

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

            {/* Interactive scan history */}

            {result && scans.length > 0 && (
              <ScanTable
                key={page + resultKey}
                hostname={result.hostname}
                scans={overview ? scans.slice(0, 3) : scans}
              />
            )}

          </>
        )}

      </main>
    </div>
  )
}
