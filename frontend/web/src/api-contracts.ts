import type { HistoricalPrice, StatementRow, Stock } from './contracts'

const nullableNumber = (value: unknown) => value === null || (typeof value === 'number' && Number.isFinite(value))
function validDate(value: unknown): value is string {
  return typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value) && Number.isFinite(Date.parse(value)) && new Date(value).toISOString().slice(0, 10) === value
}
export function validHistory(value: unknown): value is HistoricalPrice[] {
  return Array.isArray(value) && value.every((p, i) => p && validDate(p.date) && (!i || p.date > value[i - 1].date) &&
    [p.open, p.close, p.high, p.low].every(n => Number.isFinite(n) && n > 0) && p.high >= Math.max(p.open, p.close) &&
    p.low <= Math.min(p.open, p.close) && nullableNumber(p.volume) && (p.volume === null || p.volume >= 0))
}
export function validStatements(value: unknown): value is StatementRow[] {
  return Array.isArray(value) && value.every((p, i) => p && validDate(p.date) && (!i || p.date > value[i - 1].date) &&
    [p.revenueCr, p.operatingProfitCr, p.netIncomeCr].every(nullableNumber) && (p.revenueCr === null || p.revenueCr >= 0))
}
export function validCatalog(value: unknown): value is Stock[] {
  if (!Array.isArray(value)) return false
  const ids = new Set<string>()
  return value.every(s => {
    if (!s || ![s.id, s.symbol, s.name, s.sector, s.industry].every(v => typeof v === 'string' && v.length) || ids.has(s.id) ||
      !['Active', 'SME', 'Suspended'].includes(s.status) || !Array.isArray(s.exchanges) || !s.exchanges.length || !s.exchanges.every((ex: string) => ex === 'NSE' || ex === 'BSE') ||
      !['isin', 'bseCode'].every(key => s[key] === undefined || typeof s[key] === 'string') ||
      !['price','move','capCr','volume','risk','pe','pb','roe','debt','revenueGrowth','profitGrowth','volatility','yield'].every(key => nullableNumber(s[key])) ||
      !validHistory(s.history)) return false
    ids.add(s.id); return true
  })
}
