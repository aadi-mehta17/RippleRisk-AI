import { riskService } from './risk-service'
import { volatility } from './portfolio-models'
import type { DataCoverage, Exchange, FinancialPeriod, HistoricalPrice, MarketIndex, NewsArticle, PriceThreshold, StatementRow, Stock } from './contracts'
export type { DataCoverage, Exchange, FinancialPeriod, HistoricalPrice, MarketIndex, NewsArticle, PriceThreshold, StatementRow, Stock } from './contracts'
export { validCatalog, validHistory, validStatements } from './api-contracts'

export const coverageReference: DataCoverage = { directory: 7345, active: 5603, provisional: 199, recent: 5483, dates: 68, complete: 218, period: '2019–2025' }
export const plain = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 })
export const quoteMoney = (n: number) => `₹${new Intl.NumberFormat('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(n)}`
export const pct = (value: number) => `${value >= 0 ? '+' : '−'}${Math.abs(value * 100).toFixed(2)}%`
export const marketDate = (date: Date) => new Intl.DateTimeFormat('en-GB', { day: '2-digit', month: 'short', year: 'numeric', timeZone: 'Asia/Kolkata' }).format(date)
export const riskLevel = (n: number) => n < 20 ? 'Very low' : n < 40 ? 'Low' : n < 60 ? 'Moderate' : n < 80 ? 'High' : 'Very high'
export const thresholdMet = (price: number | null, rule: PriceThreshold) => price !== null && (rule.direction === 'above' ? price >= rule.target : price <= rule.target)
export const watchKey = (stock: Stock) => stock.pilotId ?? stock.id
export function sharedCloses(a: HistoricalPrice[], b: HistoricalPrice[], limit = 30) {
  const other = new Map(b.map(p => [p.date, p.close]))
  return a.flatMap(p => other.has(p.date) ? [{ date: p.date, left: p.close, right: other.get(p.date)! }] : []).slice(-limit)
}

const examples = [
  ['RELIANCE', 'Reliance Industries', 'Energy', 'Integrated oil & gas', 1417.5, 1918000, '500325', 'INE002A01018'],
  ['TCS', 'Tata Consultancy Services', 'Technology', 'IT services', 3474.8, 1256000, '532540', 'INE467B01029'],
  ['INFY', 'Infosys', 'Technology', 'IT services', 1572.4, 654000, '500209', 'INE009A01021'],
  ['HDFCBANK', 'HDFC Bank', 'Banking', 'Private banking', 1826.1, 1391000, '500180', 'INE040A01034'],
  ['ICICIBANK', 'ICICI Bank', 'Banking', 'Private banking', 1381.7, 964000, '532174', 'INE090A01021'],
  ['SBIN', 'State Bank of India', 'Banking', 'Public banking', 812.3, 725000, '500112', 'INE062A01020'],
  ['ITC', 'ITC', 'Consumer staples', 'Diversified staples', 412.35, 517000, '500875', 'INE154A01025'],
  ['HINDUNILVR', 'Hindustan Unilever', 'Consumer staples', 'Personal care', 2320.25, 545000, '500696', 'INE030A01027'],
  ['MARUTI', 'Maruti Suzuki', 'Automotive', 'Passenger vehicles', 12540.6, 394000, '532500', 'INE585B01010'],
  ['M&M', 'Mahindra & Mahindra', 'Automotive', 'Vehicles & farm equipment', 3022.4, 376000, '500520', 'INE101A01026'],
  ['TATASTEEL', 'Tata Steel', 'Metals', 'Steel', 159.2, 199000, '500470', 'INE081A01020'],
  ['BHARTIARTL', 'Bharti Airtel', 'Telecom', 'Telecommunications', 1826.6, 1094000, '532454', 'INE397D01024'],
  ['SUNPHARMA', 'Sun Pharma', 'Healthcare', 'Pharmaceuticals', 1714.85, 411000, '524715', 'INE044A01036'],
  ['ASIANPAINT', 'Asian Paints', 'Consumer goods', 'Paints & coatings', 2328.55, 223000, '500820', 'INE021A01026'],
  ['LT', 'Larsen & Toubro', 'Infrastructure', 'Engineering & construction', 3524.6, 485000, '500510', 'INE018A01030'],
  ['NTPC', 'NTPC', 'Energy', 'Power generation', 338.9, 328000, '532555', 'INE733E01010'],
  ['WIPRO', 'Wipro', 'Technology', 'IT services', 252.45, 266000, '507685', 'INE075A01022'],
  ['TITAN', 'Titan Company', 'Consumer goods', 'Jewellery & watches', 3461.5, 308000, '500114', 'INE280A01028'],
  ['BAJFINANCE', 'Bajaj Finance', 'Finance', 'Consumer lending', 934.05, 579000, '500034', 'INE296A01024'],
  ['ADANIPORTS', 'Adani Ports', 'Logistics', 'Ports & terminals', 1398.9, 302000, '532921', 'INE742F01042'],
] as const

function makeHistory(price: number, seed: number, base: Date, closes?: number[]): HistoricalPrice[] {
  const date = new Date(base)
  const days: Date[] = []
  while (days.length < 90) { if (![0, 6].includes(date.getUTCDay())) days.unshift(new Date(date)); date.setUTCDate(date.getUTCDate() - 1) }
  const round = (n: number) => Math.round(n * 100) / 100
  const curve = (i: number) => Math.sin(i * .39 + seed) * .027 + Math.cos(i * 1.8 + seed) * .008 + i * (.0011 + (seed % 4) * .00015)
  const sequence = closes ?? days.map((_, i) => round(price * (1 + curve(i) - curve(89))))
  return days.map((day, i) => {
    const close = sequence[i], open = round((sequence[i - 1] ?? close) * (1 + Math.sin(i + seed) * .004))
    return { date: day.toISOString().slice(0, 10), close, open, high: round(Math.max(close, open) * 1.006), low: round(Math.min(close, open) * .994), volume: Math.round((100000 + seed * 89000) * (1 + .55 * Math.sin(i + seed))) }
  })
}
export function demoStocks(asOf: Date): Stock[] {
  const entries = [
    ...examples.map(([symbol, name, sector, industry, price, capCr, bseCode, isin]) => ({ id: isin, symbol, name, sector, industry, price, capCr, bseCode, isin, exchanges: ['NSE', 'BSE'] as Exchange[] })),
    ...riskService.companies.map((c, i) => ({ id: `demo:${c.id}`, symbol: c.id, name: c.name, sector: c.sector, industry: c.sector, price: c.price, capCr: 8700 + i * 5100, exchanges: [c.exchange], pilotId: c.id })),
  ]
  const priced: Stock[] = entries.map((entry, i) => {
    const history = makeHistory(entry.price, i + 2, asOf, 'pilotId' in entry ? riskService.history(entry.pilotId, 90, asOf).map(p => p.price) : undefined)
    const annualVol = volatility(history.map(p => p.close))
    return { ...entry, status: 'Active', history, move: entry.price / history.at(-2)!.close - 1, volume: history.at(-1)!.volume, risk: 'pilotId' in entry ? Math.min(95, Math.round(annualVol * 150)) : null, volatility: annualVol, pe: 9 + (i * 7 % 38), pb: (12 + (i * 7 % 65)) / 10, roe: (7 + (i * 3 % 25)) / 100, debt: .14 + (i * 19 % 210) / 100, revenueGrowth: (3 + (i * 3 % 22)) / 100, profitGrowth: (-5 + (i * 7 % 34)) / 100, yield: (.1 + (i * 3 % 42) / 10) / 100 }
  })
  const unpriced = (symbol: string, name: string, status: Stock['status']): Stock => ({ id: `demo:${symbol}`, symbol, name, status, sector: 'Industrials', industry: 'Equipment', exchanges: ['BSE'], history: [], price: null, move: null, capCr: null, volume: null, risk: null, pe: null, pb: null, roe: null, debt: null, revenueGrowth: null, profitGrowth: null, volatility: null, yield: null })
  return [...priced, unpriced('VARN', 'Varna Equipment', 'SME'), unpriced('RIVA', 'Riva Industrial', 'Suspended')]
}

export const indices = (offset = 0): MarketIndex[] => ([
  ['NIFTY 50', 24782.35, 142.55], ['SENSEX', 81596.63, 438.21], ['NIFTY BANK', 55284.9, 321.6], ['NIFTY IT', 37722.15, -233.3], ['NIFTY AUTO', 23459.7, 185.75], ['INDIA VIX', 13.52, -.36],
] as const).map(([name, close, delta], i) => {
  const value = close - offset * delta * .44
  const change = offset ? delta * Math.cos(offset + i * .35) : delta
  return { name, value, change, points: Array.from({ length: 16 }, (_, j) => value + change * ((j - 15) / 12 + Math.sin((j - 15) * 1.45 + i) * .19 - Math.sin(i) * .19)) }
})

export const newsArticles: NewsArticle[] = [
  { id: 'steel-sourcing', headline: 'Vyra Steel tests a second feedstock route', publisher: 'RippleRisk Research Desk · Demo', hoursAgo: 3, companyId: 'VYRA', sentiment: 'Positive', impact: 'Moderate', summary: 'A second source could reduce reliance on a single supplier. The potential benefit is not included in the current stress model.', scenario: 'Supply disruption' },
  { id: 'auto-demand', headline: 'Surya Auto reports softer order growth', publisher: 'RippleRisk Research Desk · Demo', hoursAgo: 7, companyId: 'SURY', sentiment: 'Negative', impact: 'High', summary: 'Weaker demand could leave suppliers with fewer orders. Use a production shutdown scenario to explore the direction of the exposure, not its likelihood.', scenario: 'Production shutdown' },
  { id: 'lending', headline: 'Kaveri Bank reviews its industrial loan book', publisher: 'RippleRisk Research Desk · Demo', hoursAgo: 14, companyId: 'KAVR', sentiment: 'Neutral', impact: 'Moderate', summary: 'This fictional announcement highlights how stress at a major borrower could travel back to its lenders.', scenario: 'Rate rise' },
]

export function searchStocks<T extends Stock>(stocks: T[], term: string) {
  const words = term.toLowerCase().trim().split(/\s+/).filter(Boolean)
  return words.length ? stocks.filter(s => {
    const key = `${s.name} ${s.symbol} ${s.sector} ${s.industry} ${s.isin ?? ''} ${s.bseCode ?? ''} ${s.exchanges.join(' ')} ${s.exchanges.length === 2 ? 'dual listed' : ''}`.toLowerCase()
    return words.every(word => key.includes(word))
  }) : stocks
}

export type ScreenField = 'capCr' | 'price' | 'revenueGrowth' | 'profitGrowth' | 'pe' | 'pb' | 'roe' | 'debt' | 'yield' | 'volatility' | 'volume' | 'risk'
export type Condition = { field: ScreenField; op: 'gte' | 'lte'; limit: string }
export const percentFields: ReadonlySet<ScreenField> = new Set(['revenueGrowth', 'profitGrowth', 'roe', 'yield', 'volatility'])
export function applyScreen(stocks: Stock[], conditions: Condition[], join: 'AND' | 'OR') {
  const valid = conditions.filter(c => c.limit.trim() && Number.isFinite(Number(c.limit)))
  if (!valid.length) return stocks
  return stocks.filter(stock => {
    const matches = (c: Condition) => {
      const value = stock[c.field], limit = Number(c.limit) / (percentFields.has(c.field) ? 100 : 1)
      return value !== null && (c.op === 'gte' ? value >= limit : value <= limit)
    }
    return join === 'AND' ? valid.every(matches) : valid.some(matches)
  })
}

export function demoStatements(stock: Stock, period: FinancialPeriod): StatementRow[] {
  if (stock.capCr === null || stock.pe === null || !stock.history.length) return []
  const latest = new Date(stock.history.at(-1)!.date)
  const fy = latest.getUTCFullYear() - Number(latest.getUTCMonth() < 3)
  const revenue = stock.capCr / Math.max(3, stock.pe / 4), profit = stock.capCr / stock.pe
  const annual = Array.from({ length: 3 }, (_, i) => {
    const yearsAgo = 2 - i
    const sales = revenue / (1 + (stock.revenueGrowth ?? 0)) ** yearsAgo
    const net = profit / (1 + (stock.profitGrowth ?? 0)) ** yearsAgo
    return { date: `${fy - yearsAgo}-03-31`, revenueCr: sales, operatingProfitCr: net * 1.32, netIncomeCr: net }
  })
  if (period === 'Annual') return annual
  return annual.slice(-2).flatMap(row => {
    const year = Number(row.date.slice(0, 4))
    return [`${year - 1}-06-30`, `${year - 1}-09-30`, `${year - 1}-12-31`, row.date].map((date, i) => {
      const weight = [.23, .24, .25, .28][i]
      return { date, revenueCr: row.revenueCr * weight, operatingProfitCr: row.operatingProfitCr * weight, netIncomeCr: row.netIncomeCr * weight }
    })
  })
}
