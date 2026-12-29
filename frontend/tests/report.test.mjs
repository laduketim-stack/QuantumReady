import test from 'node:test'
import assert from 'node:assert/strict'
import { reportData, openReport } from '../src/report.ts'

const history = {
  hostname: 'portal.test',
  scans: [
    { id: 2, scan_time: '2026-12-01 12:00:00', key_exchange: 'X25519' },
    {
      id: 1, scan_time: '2026-11-01 09:30:00', days_remaining: 0,
      expiration_status: 'Expired', issuer: 'CN=Test CA, OU=Lab',
      not_valid_after_utc: '2026-11-02T12:00:00+02:00',
    },
  ],
}

const fields = data => Object.fromEntries(data.sections.flatMap(section => section.rows))

test('reports only the selected scan and distinguishes report time from scan time', () => {
  const data = reportData(history, 1, new Date('2026-12-25T12:10:00Z'))
  assert.equal(data.hostname, 'portal.test')
  assert.equal(data.scanned, '2026-11-01 09:30:00 UTC')
  assert.equal(data.generated, '2026-12-25 12:10:00 UTC')
  assert.equal(fields(data).Issuer, 'CN=Test CA, OU=Lab')
  assert.equal(fields(data)['Negotiated group'], 'Not recorded')
  assert.equal(fields(data)['Key exchange quantum risk'], 'Unknown')
  assert.equal(fields(data)['Valid until'], 'Nov 2, 2026 · 10:00:00 UTC')
  assert.equal(fields(data)['Whole days remaining'], '0')
  assert.equal(fields(data)['Expiration status'], 'Expired')
})

test('missing certificate data stays unavailable', () => {
  const data = fields(reportData(history, 2))
  assert.equal(data['Valid until'], 'Not recorded')
  assert.equal(data['Whole days remaining'], 'Unknown')
  assert.equal(data['Negotiated group'], 'X25519')
})

test('unknown scan IDs are rejected before creating a window', () => {
  assert.throws(() => openReport(history, 9), /Select a saved scan/)
})

test('blocked preview is reported without throwing', t => {
  const previous = globalThis.window
  t.after(() => {
    if (previous === undefined) delete globalThis.window
    else globalThis.window = previous
  })
  globalThis.window = { open: () => null }
  assert.equal(openReport(history, 2), false)
})
