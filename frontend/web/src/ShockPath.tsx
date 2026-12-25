import { GitFork } from 'lucide-react'
import { company, impactPath, percent, type Impact } from './risk-service'

export default function ShockPath({ impacts, id, origin }: { impacts: Impact[]; id: string; origin: string }) {
  const path = impactPath(impacts, id)
  if (!path.length) return null
  return <details className="rounded-lg border border-line bg-surface px-3">
    <summary className="flex min-h-11 list-none items-center gap-2 text-sm font-semibold text-primary"><GitFork size={16} /> Why is this affected?</summary>
    <ol className="mb-3 grid gap-2 border-s border-line ps-3 text-sm">
      {path.map(hop => <li key={hop.id}><div className="flex flex-wrap items-baseline justify-between gap-x-2"><strong>{company(hop.id).name}</strong><span className="text-risk">−{percent(hop.stress)}</span></div><p className="text-muted">{hop.link ? `Hop ${hop.step} · ${hop.link.type} link from ${company(hop.link.from).name}` : hop.id === origin ? 'Shock starts here' : 'Directly hit by the scenario'}</p></li>)}
    </ol>
  </details>
}
