import type { Company, Holding, Impact, Link, Scenario } from './contracts'
export type { Company, Holding, Impact, Link, Scenario, ShockType } from './contracts'
export const shockProfiles = {
  'Price crash': { rates: [.65, .72, .93], scale: 1, detail: 'A sharp share-price drop at the starting company.' },
  'Production shutdown': { rates: [.99, .54, .76], scale: .9, detail: 'A halt in output puts the most pressure on buyers.' },
  'Supply disruption': { rates: [.95, .66, .66], scale: 1, detail: 'A shortage of inputs spreads most strongly along supply links.' },
  'Rate rise': { rates: [.49, .99, .65], scale: .63, detail: 'Higher financing costs spread most strongly along credit links.' },
  'Commodity price rise': { rates: [.92, .58, .71], scale: .72, detail: 'Rising input costs squeeze the starting company and its buyers.' },
  'Sector decline': { rates: [.72, .61, .94], scale: .82, detail: 'Companies in the starting sector take a direct hit before stress spreads.' },
  Recession: { rates: [.77, .87, .97], scale: .78, detail: 'The starting company and demand-sensitive industries take a direct hit.' },
  Bankruptcy: { rates: [.96, .98, .91], scale: 1.45, detail: 'A severe failure spreads through supply, credit and customer links.' },
} satisfies Record<Scenario['type'], { rates: [number, number, number]; scale: number; detail: string }>

const companies: Company[] = [
  { id: 'VYRA', name: 'Vyra Steel', sector: 'Metals', exchange: 'NSE', price: 820, x: 390, y: 184 },
  { id: 'SURY', name: 'Surya Auto', sector: 'Automotive', exchange: 'NSE', price: 1240, x: 237, y: 90 },
  { id: 'NEEL', name: 'Neel Grid', sector: 'Energy', exchange: 'BSE', price: 465, x: 540, y: 73 },
  { id: 'KAVR', name: 'Kaveri Bank', sector: 'Banking', exchange: 'NSE', price: 1045, x: 564, y: 248 },
  { id: 'TARA', name: 'Tara Infra', sector: 'Infrastructure', exchange: 'NSE', price: 680, x: 255, y: 276 },
  { id: 'MEGH', name: 'Megh Logistics', sector: 'Logistics', exchange: 'BSE', price: 350, x: 105, y: 183 },
  { id: 'NILA', name: 'Nila Components', sector: 'Manufacturing', exchange: 'NSE', price: 575, x: 696, y: 148 },
  { id: 'VARU', name: 'Varun Capital', sector: 'Finance', exchange: 'BSE', price: 910, x: 415, y: 322 },
  { id: 'ARUN', name: 'Aruna Digital', sector: 'Technology', exchange: 'NSE', price: 1180, x: 700, y: 312 },
]
const links: Link[] = [
  { from: 'VYRA', to: 'SURY', type: 'Supply', weight: .47, verified: true },
  { from: 'VYRA', to: 'TARA', type: 'Supply', weight: .39, verified: true },
  { from: 'VYRA', to: 'KAVR', type: 'Customer', weight: .25, verified: true },
  { from: 'NEEL', to: 'VYRA', type: 'Supply', weight: .35, verified: true },
  { from: 'KAVR', to: 'VYRA', type: 'Credit', weight: .31, verified: true },
  { from: 'SURY', to: 'MEGH', type: 'Customer', weight: .43, verified: false },
  { from: 'TARA', to: 'MEGH', type: 'Customer', weight: .24, verified: true },
  { from: 'KAVR', to: 'NILA', type: 'Credit', weight: .36, verified: false },
  { from: 'NEEL', to: 'NILA', type: 'Supply', weight: .29, verified: true },
  { from: 'VARU', to: 'TARA', type: 'Credit', weight: .32, verified: false },
  { from: 'TARA', to: 'VARU', type: 'Customer', weight: .33, verified: true },
  { from: 'SURY', to: 'NILA', type: 'Customer', weight: .32, verified: true },
].map((link, i) => ({ ...link, id: `r${i}` })) as Link[]

export const mockPortfolio: Holding[] = [{ id: 'VYRA', shares: 150 }, { id: 'SURY', shares: 120 }, { id: 'KAVR', shares: 100 }, { id: 'TARA', shares: 135 }, { id: 'MEGH', shares: 95 }]
export const industrialPortfolio: Holding[] = [{ id: 'VYRA', shares: 120 }, { id: 'NEEL', shares: 200 }, { id: 'TARA', shares: 140 }, { id: 'NILA', shares: 165 }]
export const defaultScenario: Scenario = { origin: 'VYRA', type: 'Supply disruption', severity: 35, duration: 30, depth: 4 }
export const money = (n: number) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n)
export const percent = (n: number) => `${(n * 100).toFixed(1)}%`
export const company = (id: string) => companies.find(c => c.id === id)!
export const holdingValue = (h: Holding) => company(h.id).price * h.shares
export const evidenceRecord = (link: Link) => ({
  claim: `${Math.round(link.weight * 100)}% of ${company(link.to).name}’s ${link.type === 'Credit' ? 'borrowings' : link.type === 'Supply' ? 'input costs' : 'revenue'} is attributed to ${company(link.from).name} in the demo dataset.`,
  source: link.verified ? `${company(link.to).name} annual report (fictional)` : 'Industry note (fictional)',
  year: 2024,
})
export const evidence = (link: Link) => {
  const { claim, source, year } = evidenceRecord(link)
  return `${claim} ${source}, ${year}.`
}
export const depends = (link: Link) => `${company(link.to).name} ${link.type === 'Credit' ? 'borrows from' : link.type === 'Supply' ? 'buys from' : 'earns revenue from'} ${company(link.from).name}`

export function networkDistances(start: string, edges: Link[]) {
  const distances = new Map([[start, 0]])
  const queue = [start]
  for (const id of queue) {
    for (const edge of edges) {
      const neighbor = edge.from === id ? edge.to : edge.to === id ? edge.from : undefined
      if (!neighbor || distances.has(neighbor)) continue
      distances.set(neighbor, distances.get(id)! + 1)
      queue.push(neighbor)
    }
  }
  return distances
}

function simulate(s: Scenario): Impact[] {
  const profile = shockProfiles[s.type]
  const durationFactor = Math.max(.4, Math.min(1.3, 1 + .25 * Math.log2(s.duration / 30)))
  const intensity = s.severity / 100
  const impact: Impact[] = [{ id: s.origin, step: 0, stress: Math.min(1, intensity * profile.scale * durationFactor) }]
  const peers = companies.filter(c => c.id !== s.origin && (
    (s.type === 'Sector decline' && c.sector === company(s.origin).sector) ||
    (s.type === 'Recession' && ['Automotive', 'Manufacturing', 'Infrastructure'].includes(c.sector))
  ))
  impact.push(...peers.map(c => ({ id: c.id, step: 0, stress: impact[0].stress * .65 })))
  const rates = { Supply: profile.rates[0], Credit: profile.rates[1], Customer: profile.rates[2] }
  for (let step = 1; step <= s.depth; step++) {
    const next = new Map<string, Impact>()
    for (const parent of impact.filter(i => i.step === step - 1)) {
      for (const link of links.filter(l => l.from === parent.id)) {
        if (impact.some(i => i.id === link.to)) continue
        const stress = parent.stress * link.weight * rates[link.type]
        if (stress >= .003 && stress > (next.get(link.to)?.stress ?? 0)) next.set(link.to, { id: link.to, step, stress, link })
      }
    }
    if (!next.size) break
    impact.push(...next.values())
  }
  return impact
}

export function impactPath(impacts: Impact[], id: string) {
  const byId = new Map(impacts.map(impact => [impact.id, impact]))
  const path: Impact[] = []
  let current = byId.get(id)
  while (current) {
    path.unshift(current)
    const parent = current.link ? byId.get(current.link.from) : undefined
    if (!parent || parent.step >= current.step) break
    current = parent
  }
  return path
}

function losses(holdings: Holding[], scenario: Scenario) {
  const impact = simulate(scenario)
  return holdings.map(h => {
    const hit = impact.find(i => i.id === h.id)
    const value = holdingValue(h)
    return { ...h, value, loss: value * (hit?.stress ?? 0), step: hit?.step }
  })
}

export function scenarioResults(holdings: Holding[], scenario: Scenario) {
  const before = holdings.reduce((sum, h) => sum + holdingValue(h), 0)
  const rows = losses(holdings, scenario)
  const direct = rows.reduce((sum, row) => sum + (row.step === 0 ? row.loss : 0), 0)
  const indirect = rows.reduce((sum, row) => sum + (row.step && row.step > 0 ? row.loss : 0), 0)
  const loss = direct + indirect
  return { before, after: Math.max(0, before - loss), loss, direct, indirect, rows, affectedHoldings: rows.filter(row => row.loss > 0).length }
}

function history(id: string, days = 30, asOf = new Date()) {
  const index = companies.findIndex(c => c.id === id)
  return Array.from({ length: days }, (_, i) => {
    const day = new Date(asOf)
    const offset = i - days + 1
    day.setUTCDate(day.getUTCDate() + offset)
    const curve = (j: number) => Math.sin(j * .31 + index * .83) * .026 + Math.cos(j * 1.67 + index * 1.57) * .014 + Math.sin(j * .88 + index) * .013 + j * .0018
    return { date: day.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', timeZone: 'Asia/Kolkata' }), price: Math.round(company(id).price * (1 + curve(offset) - curve(0))) }
  })
}

function overview(holdings: Holding[], asOf: Date) {
  const quotes = companies.map(c => {
    const prices = history(c.id, 90, asOf)
    const recent = prices.slice(-7).map(p => p.price)
    return { ...c, prices, move: c.price / prices.at(-2)!.price - 1,
      activity: 110000 + companies.indexOf(c) * 27000, swing: Math.max(...recent) / Math.min(...recent) - 1 }
  })
  const series = quotes[0].prices.map((p, i) => ({
    date: p.date, value: holdings.reduce((sum, h) => sum + h.shares * quotes.find(c => c.id === h.id)!.prices[i].price, 0),
  }))
  const total = series.at(-1)!.value, previous = series.at(-2)!.value
  const cost = holdings.reduce((sum, h) => sum + h.shares * (h.cost ?? quotes.find(c => c.id === h.id)!.prices[0].price), 0)
  const sectors = [...new Set(holdings.map(h => company(h.id).sector))].map(name => {
    const value = holdings.filter(h => company(h.id).sector === name).reduce((sum, h) => sum + holdingValue(h), 0)
    return { name, value, weight: total ? value / total : 0 }
  }).sort((a, b) => b.value - a.value)
  return { total, daily: total - previous, dailyRate: previous ? total / previous - 1 : 0, overall: total - cost, overallRate: cost ? total / cost - 1 : 0, series, sectors, quotes }
}

export function portfolioRiskIndex(lossRate: number, largestSectorWeight: number) {
  return Math.min(100, Math.round((lossRate * 2 + largestSectorWeight * .85) * 100))
}

const marketSnapshot = async (signal?: AbortSignal) => {
  await new Promise<void>((resolve, reject) => {
    if (signal?.aborted) { reject(signal.reason); return }
    const onAbort = () => { clearTimeout(timer); reject(signal?.reason) }
    const timer = setTimeout(() => { signal?.removeEventListener('abort', onAbort); resolve() }, 350)
    signal?.addEventListener('abort', onAbort, { once: true })
  })
  return new Date()
}

function correlation(a: string, b: string) {
  const asOf = new Date()
  const returns = (id: string) => {
    const prices = history(id, 30, asOf)
    return prices.slice(1).map(({ price }, i) => price / prices[i].price - 1)
  }
  const x = returns(a), y = returns(b)
  const demean = (v: number[]) => v.map(n => n - v.reduce((a, b) => a + b, 0) / v.length)
  const dx = demean(x), dy = demean(y)
  return dx.reduce((a, n, i) => a + n * dy[i], 0) / Math.sqrt(dx.reduce((a, n) => a + n * n, 0) * dy.reduce((a, n) => a + n * n, 0))
}

function monteCarlo(holdings: Holding[], scenario: Scenario) {
  const total = holdings.reduce((sum, h) => sum + holdingValue(h), 0)
  const base = losses(holdings, scenario).reduce((sum, h) => sum + h.loss, 0)
  let seed = 981013
  const random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) + 1) / 4294967297
  const draws = Array.from({ length: 1000 }, () => {
    const z = Math.sqrt(-2 * Math.log(random())) * Math.cos(2 * Math.PI * random())
    return total ? Math.min(total, Math.max(0, base * (1 + z * .35) + total * z * .012)) : 0
  }).sort((a, b) => a - b)
  return { draws, average: draws.reduce((a, b) => a + b, 0) / 1000, var95: draws[949], tail: draws.slice(950).reduce((a, b) => a + b, 0) / 50, over10: draws.filter(n => n > total * .1).length / 1000 }
}

// The UI talks to this typed mock adapter; a future FastAPI client belongs here.
export const riskService = { companies, links, simulate, losses, history, correlation, monteCarlo, overview, marketSnapshot }
