import type { HistoryResult, Scan } from './scan'

const fields = [
  'id', 'scan_time', 'tls_version', 'public_key', 'key_size', 'curve',
  'signature_algorithm', 'issuer', 'not_valid_before_utc', 'not_valid_after_utc',
  'certificate_risk', 'key_exchange', 'key_exchange_risk',
  'days_remaining', 'expiration_status',
] as const satisfies readonly (keyof Scan)[]

function cell(value: string | number | null) {
  let text = String(value ?? '')
  // Treat formula-like text as literal when opened in a spreadsheet.
  if (typeof value === 'string' && /^[\s\p{Cf}]*[=+@\-＝＋＠－]/u.test(text)) {
    text = "'" + text
  }
  return '"' + text.replaceAll('"', '""') + '"'
}

export function historyCsv({ hostname, scans }: HistoryResult) {
  const rows = [['hostname', ...fields].map(cell).join(',')]
  for (const scan of scans) {
    rows.push([hostname, ...fields.map(field => scan[field])].map(cell).join(','))
  }
  return '\uFEFF' + rows.join('\r\n') + '\r\n'
}

export function downloadHistory(history: HistoryResult) {
  const file = new Blob([historyCsv(history)], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(file)
  try {
    const link = document.createElement('a')
    link.href = url
    link.download = 'QuantumReady-' + history.hostname.replace(/[^a-z0-9.-]/gi, '_') + '.csv'
    document.body.append(link)
    try {
      link.click()
    } finally {
      link.remove()
    }
  } finally {
    window.setTimeout(() => URL.revokeObjectURL(url), 30000)
  }
}
