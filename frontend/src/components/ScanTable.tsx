import { Fragment, useState } from 'react'
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ChevronRight,
} from 'lucide-react'

export type Scan = {
  id: number
  scan_time: string
  certificate_risk: string | null
  key_exchange: string | null
  key_exchange_risk: string | null
}

const columns = [
  ['id', 'Scan ID'],
  ['scan_time', 'Time (UTC)'],
  ['certificate_risk', 'Certificate'],
  ['key_exchange_risk', 'Key exchange'],
] as const

type Column = (typeof columns)[number][0]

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

function Risk({ value }: { value: string | null }) {
  const label = value?.trim() || 'Unavailable'
  let color = 'text-muted'

  switch (label.toLowerCase()) {
    case 'vulnerable':
      color = 'text-vulnerable'
      break

    case 'hybrid post-quantum':
      color = 'text-hybrid'
      break

    case 'post-quantum':
      color = 'text-emerald-300'
      break
  }

  return <span className={color}>{label}</span>
}

export default function ScanTable({ hostname, scans }: Props) {
  const [column, setColumn] = useState<Column>('scan_time')
  const [desc, setDesc] = useState(true)
  const [open, setOpen] = useState<number | null>(null)

  function sortBy(next: Column) {
    setDesc(next === column ? !desc : next === 'scan_time')
    setColumn(next)
  }

  const sorted = [...scans].sort((a, b) => {
    const diff = column === 'id'
      ? a.id - b.id
      : (a[column]?.trim() || 'Unavailable').localeCompare(
          b[column]?.trim() || 'Unavailable'
        )

    return (desc ? -diff : diff) || b.id - a.id
  })

  return (
    <div className="overflow-hidden rounded-2xl border border-line bg-card">

      <table
        aria-label={`Saved scans for ${hostname}`}
        className="w-full text-left text-sm max-lg:block"
      >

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

          {sorted.map(scan => {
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

                    <Risk value={scan.certificate_risk} />
                  </td>

                  {/* Key exchange risk */}

                  <td>
                    <span className="text-muted lg:hidden">
                      Key exchange · {' '}
                    </span>

                    <Risk value={scan.key_exchange_risk} />
                  </td>

                </tr>

                {/* Expanded scan details */}

                {expanded && (
                  <tr className="bg-sidebar max-lg:block">

                    <td
                      colSpan={4}
                      className="wrap-anywhere p-5 max-lg:block"
                    >

                      <p>
                        <span className="text-muted">
                          Hostname · {' '}
                        </span>
                        {hostname}
                      </p>

                      <p className="mt-2">
                        <span className="text-muted">
                          Negotiated group · {' '}
                        </span>

                        <code>
                          {scan.key_exchange?.trim() || 'Unavailable'}
                        </code>
                      </p>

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