import { Fragment, useMemo, useState } from 'react'
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ChevronRight,
} from 'lucide-react'

import { orderedScans, scanPage, type Column } from '../scanPages.mjs'
import RiskLabel from './RiskLabel'
import { ScanDetails } from './ScanDetails'
import type { Scan } from '../scan'

// Keep the existing import path available to ScanBanner.
export type { Scan } from '../scan'

const columns = [
  ['id', 'Scan ID'],
  ['scan_time', 'Time (UTC)'],
  ['certificate_risk', 'Certificate'],
  ['key_exchange_risk', 'Key exchange'],
] as const

type Props = {
  hostname: string
  scans: Scan[]
}

const dateFormat = new Intl.DateTimeFormat('en-US', {
  month: 'short',
  day: 'numeric',
  year: 'numeric',
  timeZone: 'UTC',
})

export default function ScanTable({ hostname, scans }: Props) {
  const [column, setColumn] = useState<Column>('scan_time')
  const [desc, setDesc] = useState(true)
  const [open, setOpen] = useState<number | null>(null)

  const [requested, setRequested] = useState(1)
  const sorted = useMemo(() => orderedScans(scans, column, desc), [scans, column, desc])
  const { rows, page, pages, first, last } = scanPage(sorted, requested)

  function move(next: number) {
    setOpen(null)
    setRequested(next)
  }

  function sortBy(next: Column) {
    move(1)
    setDesc(next === column ? !desc : next === 'scan_time')
    setColumn(next)
  }

  const pager = 'min-h-11 cursor-pointer rounded-lg px-3 text-accent hover:bg-accent/10 disabled:cursor-default disabled:text-muted disabled:opacity-60'

  return (
    <div className="overflow-hidden rounded-2xl border border-line bg-card">

      {pages > 1 && (
        <nav aria-label="Scan pages" className="flex flex-wrap items-center justify-between gap-1 border-b border-line px-3 py-2 text-sm">
          <span role="status" className="px-2 tabular-nums text-muted">
            {first}–{last} of {sorted.length} scans · Page {page} of {pages}
          </span>
          <div className="flex">
            <button className={pager} disabled={page === 1} onClick={() => move(page - 1)}>
              Previous page
            </button>
            <button className={pager} disabled={page === pages} onClick={() => move(page + 1)}>
              Next page
            </button>
          </div>
        </nav>
      )}

      <table
        aria-label={`Saved scans for ${hostname}`}
        className="w-full table-fixed text-left text-sm max-lg:block lg:[&_td]:wrap-anywhere"
      >

        <colgroup className="max-lg:hidden">
          <col className="w-[17%]" />
          <col className="w-[32%]" />
          <col className="w-[21%]" />
          <col className="w-[30%]" />
        </colgroup>

        {/* Column headings */}

        <thead className="bg-sidebar text-xs text-muted max-lg:block">
          <tr className="max-lg:grid max-lg:grid-cols-2">

            {columns.map(([key, title]) => {
              const active = key === column

              const Icon = !active
                ? ArrowUpDown
                : desc
                  ? ArrowDown
                  : ArrowUp

              return (
                <th
                  key={key}
                  scope="col"
                  aria-sort={
                    active
                      ? (desc ? 'descending' : 'ascending')
                      : undefined
                  }
                >
                  <button
                    onClick={() => sortBy(key)}
                    className="
                      flex w-full cursor-pointer
                      items-center gap-2 px-3 py-3
                      font-medium hover:text-primary
                      sm:px-5
                    "
                  >
                    {title}

                    <Icon
                      size={14}
                      aria-hidden="true"
                      className={active ? 'text-accent' : ''}
                    />

                  </button>
                </th>
              )
            })}

          </tr>
        </thead>

        {/* Scan records */}

        <tbody className="max-lg:block">

          {rows.map(scan => {
            const expanded = open === scan.id

            const utc = scan.scan_time.replace(' ', 'T') + 'Z'
            const date = new Date(utc)

            return (
              <Fragment key={scan.id}>

                <tr className="
                  relative border-t border-line
                  hover:bg-accent/5
                  focus-within:bg-accent/10
                  max-lg:grid max-lg:gap-2 max-lg:p-4
                  lg:[&>td]:px-5 lg:[&>td]:py-4
                ">

                  {/* Scan ID */}

                  <td>
                    <button
                      aria-expanded={expanded}
                      aria-label={`Details for scan ${scan.id}`}
                      onClick={() => setOpen(
                        expanded ? null : scan.id
                      )}
                      className="
                        cursor-pointer font-semibold
                        after:absolute after:inset-0
                      "
                    >
                      #{scan.id}

                      <ChevronRight
                        size={16}
                        aria-hidden="true"
                        className={`
                          ml-2 inline text-accent
                          ${expanded ? 'rotate-90' : ''}
                        `}
                      />

                    </button>
                  </td>

                  {/* Timestamp */}

                  <td className="tabular-nums">
                    {Number.isNaN(date.getTime()) ? (
                      'Time unavailable'
                    ) : (
                      <time dateTime={utc}>
                        {dateFormat.format(date)} · {utc.slice(11, 19)}
                        <span className="lg:hidden"> UTC</span>
                      </time>
                    )}
                  </td>

                  {/* Certificate risk */}

                  <td>
                    <span className="text-muted lg:hidden">
                      Certificate · {' '}
                    </span>

                    <RiskLabel value={scan.certificate_risk} />
                  </td>

                  {/* Key exchange risk */}

                  <td>
                    <span className="text-muted lg:hidden">
                      Key exchange · {' '}
                    </span>

                    <RiskLabel value={scan.key_exchange_risk} />
                  </td>

                </tr>

                {/* Expanded scan details */}

                {expanded && (
                  <tr className="border-t border-line bg-sidebar max-lg:block">

                    <td colSpan={4} className="p-0 max-lg:block">
                      <ScanDetails hostname={hostname} scan={scan} />
                    </td>
                  </tr>
                )}

              </Fragment>
            )
          })}

        </tbody>
      </table>
    </div>
  )
}
