import assert from 'node:assert/strict'
import test from 'node:test'
import { orderedScans, scanPage } from '../src/scanPages.mts'

const scans = Array.from({length: 51}, (_, index) => ({
  id: index + 1, scan_time: '2026-01-01 00:00:00', certificate_risk: index ? null : 'Hybrid',
}))

test('timestamp ties stay newest ID first across page boundaries without changing export order', () => {
  const sorted = orderedScans(scans, 'scan_time', true)
  const pages = [1, 2, 3].map(n => scanPage(sorted, n))
  assert.deepEqual(pages.map(p => [p.first, p.last]), [[1,25], [26,50], [51,51]])
  assert.deepEqual(pages.flatMap(p => p.rows), [...scans].reverse())
  assert.equal(scans[0].id, 1)
})

test('sorting applies to the whole history, including missing classifications', () => {
  assert.equal(scanPage(orderedScans([...scans].reverse(), 'id', false), 1).rows[0].id, 1)
  assert.equal(scanPage(orderedScans(scans, 'certificate_risk', false), 1).rows[0].id, 1)
  assert.equal(scanPage(orderedScans(scans, 'key_exchange_risk', true), 1).rows[0].id, 51)
})

test('a shorter history clamps to a real page and exact multiples have no empty page', () => {
  const last = scanPage(scans.slice(0, 50), 3)
  assert.deepEqual([last.page, last.pages, last.rows.length], [2, 2, 25])
  assert.equal(scanPage(scans.slice(0, 25), 2).page, 1)
  assert.equal(scanPage([], 1).first, 0)
})
