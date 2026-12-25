import { networkDistances, riskService, type Link } from './risk-service'

export type CorrelationEdge = { id: string; from: string; to: string; coefficient: number }
export type EvidenceKind = 'verified' | 'hypothetical' | 'correlation'
export type DependencyEdge = (Link & { kind: 'verified' | 'hypothetical' }) | (CorrelationEdge & { kind: 'correlation' })
export type DependencyFilters = {
  kinds: EvidenceKind[]; type: 'All types' | Link['type']; sector: string; minimum: number;
  holdingsOnly: boolean; focus: string; depth: string; direction: 'Both' | 'Upstream' | 'Downstream'
}
export const defaultDependencyFilters: DependencyFilters = {
  kinds: ['verified', 'hypothetical', 'correlation'], type: 'All types', sector: 'All sectors',
  minimum: 0, holdingsOnly: false, focus: 'VYRA', depth: 'all', direction: 'Both',
}
export const evidenceLabels: Record<EvidenceKind, string> = {
  verified: 'Verified in demo', hypothetical: 'Hypothetical', correlation: 'Correlation',
}
export const dependencyEdges: DependencyEdge[] = [
  ...riskService.links.map(link => ({ ...link, kind: link.verified ? 'verified' as const : 'hypothetical' as const })),
  ...riskService.companies.flatMap((a, i) => riskService.companies.slice(i + 1)
    .filter(b => !riskService.links.some(l => (l.from === a.id && l.to === b.id) || (l.from === b.id && l.to === a.id)))
    .map(b => ({ kind: 'correlation' as const, id: `corr-${a.id}-${b.id}`, from: a.id, to: b.id, coefficient: riskService.correlation(a.id, b.id) })))
    .filter(e => Number.isFinite(e.coefficient)).sort((a, b) => Math.abs(b.coefficient) - Math.abs(a.coefficient)).slice(0, 4),
]

export function dependencyView(filters: DependencyFilters, owned: string[]) {
  const { sector, type, kinds, minimum, holdingsOnly, depth, focus, direction } = filters
  const eligible = riskService.companies.filter(c => sector === 'All sectors' || c.sector === sector)
  const sectorIds = new Set(eligible.map(c => c.id))
  const links = dependencyEdges.filter(e => kinds.includes(e.kind) &&
    ((e.kind === 'correlation' && type === 'All types' && direction === 'Both') || (e.kind !== 'correlation' && (type === 'All types' || e.type === type) && e.weight >= minimum / 100)) &&
    (sectorIds.has(e.from) || sectorIds.has(e.to)) &&
    (!holdingsOnly || owned.includes(e.from) || owned.includes(e.to)))
  const directed = links.filter(e => e.kind !== 'correlation')
  const distances = direction === 'Both' ? networkDistances(focus, directed) : directedDistances(focus, directed, direction)
  const maxDepth = depth === 'all' ? (direction === 'Both' ? null : Infinity) : Number(depth)
  const inRange = (id: string) => maxDepth === null || (distances.has(id) && distances.get(id)! <= maxDepth)
  const shown = links.filter(link => inRange(link.from) && inRange(link.to) && (direction === 'Both' ||
    distances.get(direction === 'Downstream' ? link.from : link.to)! < maxDepth!))
  const connected = new Set(shown.flatMap(e => [e.from, e.to]))
  return {
    edges: shown,
    nodes: riskService.companies.filter(c => connected.has(c.id) ||
      (sectorIds.has(c.id) && inRange(c.id) && (!holdingsOnly || owned.includes(c.id)) && (type === 'All types' || c.id === focus))),
  }
}

function directedDistances(focus: string, edges: Link[], direction: 'Upstream' | 'Downstream') {
  const result = new Map([[focus, 0]])
  const queue = [focus]
  const start = direction === 'Downstream' ? 'from' : 'to', end = start === 'from' ? 'to' : 'from'
  for (const id of queue) for (const edge of edges) {
    if (edge[start] === id && !result.has(edge[end])) {
      result.set(edge[end], result.get(id)! + 1)
      queue.push(edge[end])
    }
  }
  return result
}
