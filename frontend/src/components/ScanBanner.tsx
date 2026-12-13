import { Clock3, Globe } from 'lucide-react'

type Props = {
  hostname: string
  scan: {
    id: number
    scan_time: string
  }
}

const waves = Array.from({ length: 34 }, (_, i) => (
  <path
    key={i}
    d={`M -30 ${118 + i * 3}
        C 130 ${155 - i * 8} 240 ${245 - i * 6} 335 ${115 - i * 2.6}
        S 480 ${24 + i * 7} 610 ${80 + i * 3}`}
  />
))

export default function ScanBanner({ hostname, scan }: Props) {
  const utc = scan.scan_time.replace(' ', 'T') + 'Z'

  const date = new Date(utc).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    timeZone: 'UTC',
  })

  return (
    <section className="indigo relative overflow-hidden rounded-2xl p-6 sm:p-8">

      {/* Decorative waves */}

      <svg
        aria-hidden="true"
        viewBox="0 0 560 175"
        preserveAspectRatio="none"
        fill="none"
        stroke="white"
        strokeWidth="0.8"
        strokeOpacity="0.48"
        className="
          pointer-events-none absolute inset-y-0
          right-0 h-full w-[56%]
          mask-[linear-gradient(to_right,transparent,black_25%)]
        "
      >
        {waves}
      </svg>

      {/* Mobile contrast adjustment */}

      <div className="
        absolute inset-0 bg-linear-to-r
        from-[#23284F]/85 via-[#23284F]/65
        via-70% to-transparent lg:hidden
      " />

      {/* Scan information */}

      <div className="relative lg:w-[46%]">

        <p className="flex items-center gap-2 text-xs font-semibold tracking-widest">

          <Globe size={17} aria-hidden="true" />

          LATEST SCAN · #{scan.id}

        </p>

        <h2 className="my-3 wrap-anywhere text-3xl font-bold tracking-tight lg:text-4xl">
          {hostname}
        </h2>

        <time
          dateTime={utc}
          className="flex items-center gap-2 text-sm"
        >

          <Clock3
            size={16}
            aria-hidden="true"
            className="shrink-0"
          />

          {date} · {scan.scan_time.slice(11, 19)} UTC

        </time>

      </div>

    </section>
  )
}