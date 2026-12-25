import { company, riskService, type Holding } from './risk-service'

export const sampleCost = (id: string) => riskService.history(id, 90)[0].price
export const returns = (values: number[]) => values.slice(1).map((value, i) => value / values[i] - 1)
export function volatility(values: number[]) {
  if (values.length < 2 || values[0] <= 0) return 0
  const moves = returns(values)
  const mean = moves.reduce((s, n) => s + n, 0) / moves.length
  return Math.sqrt(moves.reduce((s, n) => s + (n - mean) ** 2, 0) / moves.length * 252)
}
export function importHoldings(csv: string): Holding[] {
  const lines = csv.replace(/^\uFEFF/, '').split(/\r\n|\n|\r/).map(line => line.trim()).filter(Boolean)
  const cells = (line: string) => line.split(',').map(cell => cell.trim().replace(/^"([^"]*)"$/, '$1').trim())
  const columns = cells(lines[0] ?? '').map(s => s.toLowerCase())
  const ticker = Math.max(columns.indexOf('ticker'), columns.indexOf('id')), shares = columns.indexOf('shares'), cost = columns.indexOf('cost')
  if (!lines[1] || ticker < 0 || shares < 0) throw new Error('Include ticker and shares columns plus at least one holding.')
  const seen = new Set<string>()
  return lines.slice(1).map((line, index) => {
    const row = cells(line), id = row[ticker]?.toUpperCase(), count = Number(row[shares]), basis = row[cost] ? Number(row[cost]) : undefined
    const fail = (reason: string): never => { throw new Error(`CSV row ${index + 2}: ${reason}. Nothing was imported.`) }
    if (row.length !== columns.length) fail('the number of fields does not match the header')
    if (!riskService.companies.some(c => c.id === id)) fail('unknown demo ticker')
    if (seen.has(id)) fail(`duplicate ticker ${id}`)
    if (!Number.isInteger(count) || count < 1 || count > 10000000) fail('shares must be a whole number from 1 to 1,00,00,000')
    if (basis !== undefined && (!Number.isFinite(basis) || basis < .01 || basis > 10000000)) fail('cost must be between ₹0.01 and ₹1,00,00,000')
    seen.add(id)
    return { id, shares: count, cost: basis ?? sampleCost(id) }
  })
}

export async function readPortfolioCsv(file: File): Promise<Holding[]> {
  if (!file.name.toLowerCase().endsWith('.csv')) throw new Error('Choose a .csv file.')
  if (!file.size) throw new Error('This file is empty. Add a header and at least one holding.')
  if (file.size > 1_000_000) throw new Error('Choose a CSV file no larger than 1 MB.')
  let contents: string
  try { contents = await file.text() } catch { throw new Error('Could not read the file. Choose it again or try another CSV.') }
  return importHoldings(contents)
}

export const forecastScenarios = { Baseline: 0, 'Rate rise': 0.45, 'Supply disruption': 0.72, Recession: 1.1 } as const
export type ForecastScenario = keyof typeof forecastScenarios
export function forecast(id: string, horizon: number, scenario: ForecastScenario) {
  const prices = riskService.history(id, 90)
  const links = riskService.links.filter(l => l.to === id)
  const result = (end: number) => {
    const close = prices.slice(end - 29, end + 1).map(p => p.price)
    const market = riskService.companies.map(c => {
      const track = riskService.history(c.id, 90)
      return track[end].price / track[end - 29].price - 1
    }).reduce((sum, move) => sum + move, 0) / riskService.companies.length
    const relativeMove = close.at(-1)! / close[0] - 1 - market
    const factors = [
      { title: 'Price volatility', signal: `${(volatility(close) * 100).toFixed(1)}% annualised`, weight: volatility(close) * 2 },
      { title: 'Relative momentum', signal: `${(relativeMove * 100).toFixed(1)}% vs demo market`, weight: -relativeMove * 8 },
      { title: 'Network dependencies', signal: `${links.length} incoming ${links.length === 1 ? 'link' : 'links'}`, weight: links.reduce((sum, link) => sum + link.weight, 0) * .65 },
      { title: 'Scenario and horizon', signal: `${scenario} · ${horizon} days`, weight: forecastScenarios[scenario] + .35 * Math.log2(horizon / 30) },
    ]
    const probability = 1 / (1 + Math.exp(-(-1.35 + factors.reduce((sum, f) => sum + f.weight, 0))))
    return { factors, probability }
  }
  return { ...result(89), coverage: links.length ? links.filter(l => l.verified).length / links.length : 0, linkCount: links.length, trend: [54, 61, 68, 75, 82, 89].map(i => ({ date: prices[i].date, probability: result(i).probability })) }
}

export const defaultPathConfig = { months: 12, count: 1000, drift: 8, vol: 22, confidence: 95 }
export type PathConfig = typeof defaultPathConfig
export function simulatePaths(total: number, config: PathConfig) {
  const { months, count, drift, vol, confidence } = config
  let seed = 6726019
  const random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) + 1) / 4294967297
  const sigma = vol / 100
  const paths = Array.from({ length: count }, () => {
    const values = [total]
    for (let i = 0; i < months; i++) {
      const z = Math.sqrt(-2 * Math.log(random())) * Math.cos(2 * Math.PI * random())
      values.push(values[i] * Math.exp((drift / 100 - sigma ** 2 / 2) / 12 + sigma * z / Math.sqrt(12)))
    }
    return values
  }).sort((a, b) => a[months] - b[months])
  const ends = paths.map(path => path[months])
  const quantile = (sorted: number[], p: number) => {
    const i = (sorted.length - 1) * p
    return sorted[Math.floor(i)] + (sorted[Math.ceil(i)] - sorted[Math.floor(i)]) * (i % 1)
  }
  const percentilePaths = paths[0].map((_, i) => {
    const monthly = paths.map(p => p[i]).sort((a, b) => a - b)
    return [.05, .25, .5, .75, .95].map(p => quantile(monthly, p))
  })
  const medianPath = percentilePaths.map(row => row[2])
  const tailSize = Math.ceil(count * (100 - confidence) / 100)
  return {
    median: medianPath[months], best: ends[count - 1], worst: ends[0],
    chance: ends.filter(n => n < total * (1 - 1e-12)).length / count,
    var: total - quantile(ends, (100 - confidence) / 100),
    cvar: total - ends.slice(0, tailSize).reduce((s, n) => s + n, 0) / tailSize,
    ends, percentilePaths, medianPath,
  }
}
