export default function RiskLabel({ value }: { value: string | null }) {
  const label = value?.trim() || 'Unavailable'
  let color = 'text-muted'

  switch (label.toLowerCase()) {
    case 'vulnerable':
    case 'quantum-vulnerable':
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
