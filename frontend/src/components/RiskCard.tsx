import { ArrowRight, KeyRound, LockKeyhole } from 'lucide-react'

export type Topic = 'Certificate' | 'Key exchange'

type Props = {
  topic: Topic
  risk: string | null
  detail: string
  onGuide: (topic: Topic) => void
}

function riskColor(risk: string) {
  switch (risk.toLowerCase()) {
    case 'vulnerable':
    case 'quantum-vulnerable':
      return 'text-vulnerable'

    case 'hybrid post-quantum':
      return 'text-hybrid'

    case 'post-quantum':
      return 'text-emerald-300'

    default:
      return 'text-muted'
  }
}

export default function RiskCard({
  topic,
  risk,
  detail,
  onGuide,
}: Props) {

  const certificate = topic === 'Certificate'
  const Icon = certificate ? LockKeyhole : KeyRound
  const label = risk?.trim() || 'Unavailable'

  return (
    <section className="
      flex min-w-0 flex-col
      rounded-2xl border border-line
      bg-card p-6
    ">

      <h2 className="flex items-center gap-2 font-semibold text-muted">

        <Icon size={18} aria-hidden="true" />

        {topic}

      </h2>

      <p className={`
        mt-3 wrap-anywhere text-2xl
        font-bold tracking-tight
        ${riskColor(label)}
      `}>
        {label}
      </p>

      <p className="mt-1 mb-5 wrap-anywhere text-sm text-muted">
        {detail}
      </p>

      <button
        onClick={() => onGuide(topic)}
        className="
          mt-auto flex cursor-pointer
          items-center gap-2 self-start
          text-sm text-accent hover:underline
        "
      >
        {certificate
          ? 'Review certificate risk'
          : 'Review client coverage'}

        <ArrowRight size={16} aria-hidden="true" />

      </button>

    </section>
  )
}