import {
  ShieldCheck,
  LayoutDashboard,
  History,
  ListChecks,
} from 'lucide-react'

const links = [
  { name: 'Overview', icon: LayoutDashboard },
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
    <aside className="bg-sidebar border-line border-b p-4 md:w-60 md:border-r md:border-b-0 md:py-8">

      <div className="flex items-center gap-2 px-2 text-xl font-bold">
        <ShieldCheck className="text-accent" />
        QuantumReady
      </div>

      <nav
        aria-label="Workspace"
        className="mt-5 flex gap-1 md:mt-10 md:flex-col"
      >
        {links.map(({ name, icon: Icon }) => (
          <button
            key={name}
            onClick={() => onNavigate(name)}
            aria-current={page === name ? 'page' : undefined}
            className="
              flex flex-1 cursor-pointer items-center
              justify-center gap-2 rounded-lg py-3
              text-xs text-muted hover:bg-card
              aria-[current=page]:bg-accent/15
              aria-[current=page]:text-accent
              md:justify-start md:px-3 md:text-sm
            "
          >
            <Icon size={18} className="hidden sm:block" />
            {name}
          </button>
        ))}
      </nav>

    </aside>
  )
}