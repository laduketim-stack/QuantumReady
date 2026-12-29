import { certificateDate, keySummary } from './scan.ts'
import type { HistoryResult } from './scan.ts'

type Section = { title: string, rows: [string, string][] }

export function reportData(history: HistoryResult, id: number, now = new Date()) {
  const scan = history.scans.find(entry => entry.id === id)
  if (!scan) throw new Error('Select a saved scan for this domain.')
  const sections: Section[] = [
    {
      title: 'TLS observations',
      rows: [
        ['TLS version', scan.tls_version || 'Not recorded'],
        ['Negotiated group', scan.key_exchange || 'Not recorded'],
        ['Certificate quantum risk', scan.certificate_risk || 'Unknown'],
        ['Key exchange quantum risk', scan.key_exchange_risk || 'Unknown'],
      ],
    },
    {
      title: 'Leaf certificate',
      rows: [
        ['Public key', keySummary(scan, false)],
        ['Curve', scan.curve || 'Not recorded'],
        ['Signature algorithm', scan.signature_algorithm || 'Not recorded'],
        ['Issuer', scan.issuer || 'Not recorded'],
      ],
    },
    {
      title: 'Validity at history lookup',
      rows: [
        ['Valid from', certificateDate(scan.not_valid_before_utc)],
        ['Valid until', certificateDate(scan.not_valid_after_utc)],
        ['Expiration status', scan.expiration_status || 'Unknown'],
        ['Whole days remaining', scan.days_remaining?.toString() ?? 'Unknown'],
      ],
    },
  ]
  return {
    hostname: history.hostname,
    id,
    scanned: scan.scan_time + ' UTC',
    generated: now.toISOString().slice(0, 19).replace('T', ' ') + ' UTC',
    sections,
  }
}

// Build a standalone preview without inserting certificate text as markup.
export function openReport(history: HistoryResult, id: number) {
  const data = reportData(history, id)
  const tab = window.open('', '_blank')
  if (!tab) return false

  try {
    tab.opener = null
    const doc = tab.document
    doc.documentElement.lang = 'en'
    doc.title = 'QuantumReady-' + data.hostname + '-scan-' + data.id
    function add<K extends keyof HTMLElementTagNameMap>(
      parent: HTMLElement, tag: K, value = '',
    ) {
      const node = doc.createElement(tag)
      node.textContent = value
      parent.append(node)
      return node
    }

    const viewport = add(doc.head, 'meta')
    viewport.name = 'viewport'
    viewport.content = 'width=device-width, initial-scale=1'
    add(doc.head, 'style', styles)

    const bar = add(doc.body, 'aside')
    add(bar, 'span', 'Choose Save as PDF in the print dialog. Turn off browser headers and footers for a clean copy.')
    const print = add(bar, 'button', 'Print / Save as PDF')
    print.addEventListener('click', () => tab.print())

    const page = add(doc.body, 'main')
    const header = add(page, 'header')
    add(header, 'strong', 'QuantumReady')
    add(header, 'span', 'TLS assessment report')
    add(page, 'h1', data.hostname)
    add(page, 'p', 'Scan #' + data.id + ' · ' + data.scanned)
    for (const section of data.sections) {
      add(page, 'h2', section.title)
      const list = add(page, 'dl')
      for (const [label, value] of section.rows) {
        const row = add(list, 'div')
        add(row, 'dt', label)
        add(row, 'dd', value)
      }
    }
    add(page, 'p', 'Expiration reflects the saved certificate when history was loaded. Generating this report does not refresh the results.')
    add(page, 'p', 'Certificate and key exchange observations come from separate connections. Risk labels describe algorithm categories and cannot establish compromise or site-wide coverage.')
    add(page, 'footer', 'Generated ' + data.generated)
    return true
  } catch (error) {
    tab.close()
    throw error
  }
}

const styles = `
  * { box-sizing: border-box }
  body { margin: 0; background: #edf0f7; color: #182039; font: 11pt/1.4 Arial, sans-serif }
  main, aside { max-width: 8.5in; margin: auto; padding: 1rem }
  aside, header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .75rem }
  aside span { flex: 1 1 18rem; font-size: 10pt }
  button { background: #403d6e; color: white; border: none; padding: .9rem; border-radius: .5rem; font-weight: bold; cursor: pointer }
  main { background: white; padding: clamp(1rem, 5vw, .55in); overflow-wrap: anywhere }
  header { border-bottom: 3px solid #403d6e; padding-bottom: 8pt }
  strong { font-size: 15pt; color: #403d6e }
  h1 { font-size: 23pt; margin: 16pt 0 0 }
  h2 { color: #403d6e; font-size: 13pt; margin: 15pt 0 4pt; break-after: avoid }
  dl { margin: 0; border-top: 1px solid #aeb5cb }
  dl div { display: grid; grid-template-columns: 40% 1fr; gap: 8pt; padding: 5pt 0; border-bottom: 1px solid #dce0ed; break-inside: avoid }
  dt, p, footer { color: #46516b }
  dd { margin: 0; font-weight: bold }
  p, footer { font-size: 10pt; margin: 10pt 0 0 }
  h1 + p { margin: 0; font-size: 11pt }
  footer { border-top: 1px solid #aeb5cb; padding-top: 8pt }
  @page { margin: .55in }
  @media print {
    aside { display: none }
    main { max-width: none; padding: 0 }
    body { background: white }
  }
`
