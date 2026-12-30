import test from 'node:test'
import assert from 'node:assert/strict'
import { filterDomains, readInventory, summarizeDomains } from '../src/inventory.mts'

function domain(hostname, expiration_status = 'Unknown', not_valid_after_utc = null, days_remaining = null) {
  return {
    hostname, scan_count: 4,
    latest: {
      scan_time: '2026-12-20 08:10:42', certificate_risk: null, key_exchange_risk: null,
      expiration_status, not_valid_after_utc, days_remaining,
    },
  }
}

const examples = [
  domain('api.test', 'Outside warning window', '2027-01-20T10:00:00Z', 30),
  domain('portal.test', 'Expiring soon', '2027-01-20T08:00:00Z', 30),
  domain('static.test'),
  domain('login.test', 'Under 24 hours', '2026-12-21T12:00:00Z', 0),
  domain('old.test', 'Expired', '2026-12-20T08:00:00Z', 0),
]

test('counts one latest certificate per domain using backend thresholds, including zero days', () => {
  const { counts, rows } = summarizeDomains(examples)
  assert.deepEqual(counts, { All: 5, Expired: 1, 'Due soon': 2, Unknown: 1, Later: 1 })
  assert.deepEqual(rows.map(row => row.domain.hostname), [
    'old.test', 'login.test', 'portal.test', 'static.test', 'api.test',
  ])
  assert.equal(examples[0].hostname, 'api.test')
})

test('compares exact expiration instants across time zones and breaks ties by hostname', () => {
  const { rows } = summarizeDomains([
    domain('z.test', 'Under 24 hours', '2026-12-21T19:00:00+01:00', 0),
    domain('a.test', 'Under 24 hours', '2026-12-21T18:00:00Z', 0),
    domain('b.test', 'Under 24 hours', '2026-12-21T20:00:00+04:00', 0),
  ])
  assert.deepEqual(rows.map(row => row.domain.hostname), ['b.test', 'a.test', 'z.test'])
})

test('combines status and case-insensitive hostname filters while preserving saved spelling', () => {
  const { rows } = summarizeDomains([...examples, domain('PoRTal.staging.test', 'Unrecognized')])
  const matches = filterDomains(rows, '  PORTAL ', 'Unknown')
  assert.deepEqual(matches.map(row => row.domain.hostname), ['PoRTal.staging.test'])
  assert.equal(filterDomains(rows, 'PORTAL', 'All').length, 2)
  assert.equal(filterDomains(rows, 'portal', 'Expired').length, 0)
  assert.equal(filterDomains(rows, '', 'All').length, 6)
})

test('accepts an empty inventory and missing certificate metadata', () => {
  assert.deepEqual(readInventory({ count: 0, domains: [] }), [])
  assert.deepEqual(readInventory({ count: examples.length, domains: examples }), examples)
})

test('rejects mismatched counts, incomplete records and invalid values before display', () => {
  assert.throws(() => readInventory({ count: 1, domains: [] }))
  const item = domain('example.test')
  for (const invalid of [
    { hostname: '' }, { scan_count: 0 }, { latest: null },
    { latest: { ...item.latest, certificate_risk: {} } },
  ]) {
    assert.throws(() => readInventory({ count: 1, domains: [{ ...item, ...invalid }] }))
  }
})
