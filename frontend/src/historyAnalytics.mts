import type { Scan } from './scan'

const certificateLabels = ['Vulnerable', 'Post-quantum'] as const
const exchangeLabels = ['Quantum-vulnerable', 'Hybrid post-quantum', 'Post-quantum'] as const

type RiskLabel = typeof certificateLabels[number] | typeof exchangeLabels[number]
export type Bucket = {
  label: RiskLabel | 'Unknown' | 'Not recorded'
  count: number
}

function distribution(
  scans: readonly Scan[],
  field: 'certificate_risk' | 'key_exchange_risk',
  labels: readonly RiskLabel[],
): Bucket[] {
  const counts: Bucket[] = labels.map(label => ({ label, count: 0 }))
  const unknown: Bucket = { label: 'Unknown', count: 0 }
  const missing: Bucket = { label: 'Not recorded', count: 0 }

  for (const scan of scans) {
    const risk = scan[field]?.trim().toLowerCase()
    const bucket = risk
      ? counts.find(entry => entry.label.toLowerCase() === risk) ?? unknown
      : missing
    bucket.count++
  }
  return [...counts, unknown, missing].filter(entry => entry.count > 0)
}

// History arrives newest first. Preserve the API's ordering for tied timestamps.
export function summarizeHistory(scans: readonly Scan[], recent = false) {
  const selected = recent ? scans.slice(0, 10) : scans
  return {
    total: selected.length,
    first: selected.at(-1)?.scan_time,
    last: selected[0]?.scan_time,
    certificates: distribution(selected, 'certificate_risk', certificateLabels),
    exchanges: distribution(selected, 'key_exchange_risk', exchangeLabels),
  }
}
