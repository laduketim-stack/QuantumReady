import {
  ShieldCheck,
  LayoutDashboard,
  History,
  Globe,
  ListChecks,
} from 'lucide-react'

const links = [
  { name: 'Overview', icon: LayoutDashboard },
  { name: 'Saved domains', icon: Globe },
  { name: 'Scan history', icon: History },
  { name: 'Guidance', icon: ListChecks },
] as const

export type Page = (typeof links)[number]['name']

type Props = {
  page: Page
  onNavigate: (page: Page) => void
}

export default function Sidebar({ page, onNavigate }: Props) {
  return (
    <aside className="
      border-b border-line bg-sidebar p-4
      md:flex md:flex-wrap md:items-center md:justify-between md:gap-2 md:px-6
      lg:block lg:w-60 lg:shrink-0
      lg:border-r lg:border-b-0 lg:px-4 lg:py-8
    ">

      {/* Application branding */}

      <div className="flex items-center gap-2 px-2 text-xl font-bold">

        <ShieldCheck
          className="text-accent"
          aria-hidden="true"
        />

        QuantumReady

      </div>

      {/* Navigation */}

      <nav
        aria-label="Workspace"
        className="
          mt-5 grid grid-cols-2 gap-1 sm:flex sm:flex-wrap
          md:mt-0
          lg:mt-10 lg:flex-col
        "
      >

        {links.map(({ name, icon: Icon }) => (
          <button
            key={name}
            onClick={() => onNavigate(name)}
            aria-current={page === name ? 'page' : undefined}
            className="
              flex min-h-11 flex-1 cursor-pointer
              items-center justify-center
              gap-2 rounded-lg py-3
              text-xs text-muted
              hover:bg-card
              aria-[current=page]:bg-accent/15
              aria-[current=page]:text-accent
              md:flex-none md:px-3 md:text-sm
              lg:justify-start
            "
          >

            <Icon
              size={18}
              aria-hidden="true"
              className="hidden sm:block"
            />

            {name}

          </button>
        ))}

      </nav>

    </aside>
  )
}