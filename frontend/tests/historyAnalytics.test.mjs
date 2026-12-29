import assert from 'node:assert/strict'
import test from 'node:test'
import { summarizeHistory } from '../src/historyAnalytics.mts'
import { exampleHistory } from '../src/preview.ts'

test('empty history has no chart rows or invented time range', () => {
  assert.deepEqual(summarizeHistory([]), {
    total: 0, first: undefined, last: undefined, certificates: [], exchanges: [],
  })
})

test('preview with changed exchange and unchanged certificate counts both scans', () => {
  const history = exampleHistory('changes')
  const summary = summarizeHistory(history.scans)
  assert.equal(summary.total, 2)
  assert.deepEqual(summary.certificates, [{ label: 'Vulnerable', count: 2 }])
  assert.deepEqual(summary.exchanges, [
    { label: 'Quantum-vulnerable', count: 1 },
    { label: 'Hybrid post-quantum', count: 1 },
  ])
  assert.equal(summary.first, history.scans[1].scan_time)
  assert.equal(summary.last, history.scans[0].scan_time)
})

test('unknown classifications stay distinct from absent assessments', () => {
  const summary = summarizeHistory([
    { certificate_risk: 'Unknown', key_exchange_risk: null },
    { certificate_risk: null, key_exchange_risk: 'Unknown' },
    { certificate_risk: 'new label', key_exchange_risk: '  ' },
    { certificate_risk: '  vulnerable ', key_exchange_risk: 'POST-QUANTUM' },
  ])
  assert.deepEqual(summary.certificates, [
    { label: 'Vulnerable', count: 1 },
    { label: 'Unknown', count: 2 },
    { label: 'Not recorded', count: 1 },
  ])
  assert.deepEqual(summary.exchanges, [
    { label: 'Post-quantum', count: 1 },
    { label: 'Unknown', count: 1 },
    { label: 'Not recorded', count: 2 },
  ])
})

test('latest ten uses API order even for tied timestamps and leaves the input intact', () => {
  const scans = Object.freeze(Array.from({ length: 12 }, (_, i) => Object.freeze({
    id: 12 - i,
    scan_time: '2026-12-13 07:01:54',
    key_exchange_risk: i < 10 ? 'Hybrid post-quantum' : 'Quantum-vulnerable',
  })))
  const summary = summarizeHistory(scans, true)
  assert.equal(summary.total, 10)
  assert.deepEqual(summary.exchanges, [{ label: 'Hybrid post-quantum', count: 10 }])
  assert.deepEqual(summary.certificates, [{ label: 'Not recorded', count: 10 }])
  assert.equal(summarizeHistory(scans).total, 12)
})

test('single scan uses a denominator of one even with missing results', () => {
  const summary = summarizeHistory([{ key_exchange_risk: null }], true)
  assert.equal(summary.total, 1)
  assert.deepEqual(summary.exchanges, [{ label: 'Not recorded', count: 1 }])
})
