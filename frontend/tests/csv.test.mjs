import test from 'node:test'
import assert from 'node:assert/strict'
import { historyCsv } from '../src/csv.mts'

function csv(...scans) {
  return historyCsv({ hostname: 'portal.test', scans })
}

test('16 stable columns and no extra rows for empty history', () => {
  assert.equal(csv().split(',').length, 16)
  assert.ok(csv().startsWith('\uFEFF"hostname","id","scan_time"'))
  assert.equal(csv().split('\r\n').length, 2)
})

test('preserves order, zero days and missing metadata', () => {
  const rows = csv({ id: 3, days_remaining: 0, expiration_status: 'Expired' },
    { id: 2, issuer: null }).split('\r\n')
  assert.ok(rows[1].startsWith('"portal.test","3",'))
  assert.ok(rows[1].endsWith(',"0","Expired"'))
  assert.equal(rows[2], '"portal.test","2"' + ',""'.repeat(14))
})

test('preserves Unicode and quotes commas, line breaks and double quotes', () => {
  assert.ok(csv({ issuer: 'CN=München, "Test"\r\nCA' }).includes('"CN=München, ""Test""\r\nCA"'))
})

test('prefixes formula-like strings even after whitespace', () => {
  for (const issuer of ['=1+1', '  +1', '-1', '\t@x', '\r\n=1', '＝1']) {
    assert.ok(csv({ issuer }).includes('"\'' + issuer + '"'))
  }
})
