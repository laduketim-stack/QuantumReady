import type { HistoryResult, Scan } from './scan'

// Example data uses a fixed clock of Dec 13, 2026 at 12:00 UTC.
// The app calls these helpers only from Vite's development build.
export const scenarios = [
  ['soon', '19 days left', 'Expiring soon', 19, '2027-01-01T12:00:00Z'],
  ['later', '60 days left', 'Outside warning window', 60, '2027-02-11T12:00:00Z'],
  ['today', 'Under 24 hours', 'Under 24 hours', 0, '2026-12-13T20:00:00Z'],
  ['expired', 'Expired', 'Expired', 0, '2026-12-13T09:00:00Z'],
  ['changes', 'Compare scans', 'Expiring soon', 19, '2027-01-01T12:00:00Z'],
  ['legacy', 'Older scan', 'Unknown', null, null],
] as const

export function exampleHistory(id: string): HistoryResult | null {
  const entry = scenarios.find(item => item[0] === id)
  if (!entry) return null

  const [, , status, days, end] = entry
  const older: Scan = {
    id: 1,
    scan_time: '2026-12-13 06:59:53',
    certificate_risk: 'Vulnerable',
    key_exchange: 'X25519MLKEM768',
    key_exchange_risk: 'Hybrid post-quantum',
    tls_version: 'TLSv1.3',
    public_key: 'ECC',
    key_size: 256,
    curve: null,
    signature_algorithm: null,
    issuer: null,
    not_valid_before_utc: null,
    not_valid_after_utc: null,
    expiration_status: 'Unknown',
    days_remaining: null,
  }

  const latest: Scan = {
    ...older,
    id: 2,
    scan_time: '2026-12-13 07:01:54',
    curve: 'secp256r1',
    signature_algorithm: 'ECDSA_WITH_SHA256',
    issuer: 'CN=QuantumReady Test CA',
    not_valid_before_utc: '2026-02-12T12:00:00Z',
    not_valid_after_utc: end,
    expiration_status: status,
    days_remaining: days,
  }

  if (id === 'changes') {
    const previous: Scan = {
      ...latest,
      id: 1,
      scan_time: older.scan_time,
      key_exchange: 'X25519',
      key_exchange_risk: 'Quantum-vulnerable',
    }
    return { hostname: 'portal.example', scans: [latest, previous] }
  }

  return {
    hostname: 'portal.example',
    scans: id === 'legacy' ? [older] : [latest, older],
  }
}
