import { useMemo, useState, type ReactNode } from 'react'
import { Activity, BriefcaseBusiness, ChartNoAxesCombined, Download, Network } from 'lucide-react'
import { CardHead, Metric, card, control, primary, secondary } from './dashboard-ui'
import { exportCsv } from './MarketDirectory'
import { searchStocks, quoteMoney } from './market-service'
import { money, percent, type Coverage, type Equity, type Holdings } from './local'
import type { Holding } from './contracts'
import type { WorkspacePortfolio } from './demo-workspace'

export function quoteHoldings(holdings: Holding[], stocks: ReadonlyMap<string, Equity>) {
  const values: Holdings = {}
  const missing: string[] = []
  for (const holding of holdings) {
    const stock = stocks.get(holding.id)
    const value = stock?.price == null ? null : holding.shares * stock.price
    if (value === null || !Number.isFinite(value) || value <= 0 || value > 1e10) missing.push(holding.id)
    else values[holding.id] = value
  }
  return { values, missing }
}

export function ExchangePortfolio({
  portfolio, stocks, coverage, update, inspect, controls, initialStock,
}: {
  portfolio: WorkspacePortfolio
  stocks: Equity[]
  coverage: Coverage
  update: (holdings: Holding[]) => void
  inspect: (stock: Equity) => void
  controls: ReactNode
  initialStock?: Equity
}) {
  const [query, setQuery] = useState(initialStock?.symbol ?? '')
  const [selected, select] = useState(initialStock?.id ?? '')
  const [shares, setShares] = useState('')
  const [cost, setCost] = useState('')
  const [notice, setNotice] = useState('')
  const byId = useMemo(() => new Map(stocks.map(s => [s.id, s])), [stocks])
  const matches = useMemo(() => searchStocks(stocks, query).slice(0, 30), [stocks, query])
  const stock = byId.get(selected)
  const { values, missing } = quoteHoldings(portfolio.holdings, byId)
  const value = Object.values(values).reduce((a, b) => a + b, 0)
  const fullyPriced = !missing.length
  const day = portfolio.holdings.reduce<{ gain: number; prior: number } | null>((result, h) => {
    const move = byId.get(h.id)?.move
    if (!result || move == null || values[h.id] == null || move <= -1) return null
    const prior = values[h.id] / (1 + move)
    return { gain: result.gain + values[h.id] - prior, prior: result.prior + prior }
  }, { gain: 0, prior: 0 })
  const invested = portfolio.holdings.every(h => h.cost != null)
    ? portfolio.holdings.reduce((total, h) => total + h.shares * (h.cost ?? 0), 0) : null
  const quoteDate = (s?: Equity) => s?.quoteVenue ? coverage.venue_end[s.quoteVenue] : ''
  function choose(s: Equity) {
    select(s.id)
    setQuery(s.symbol)
    const holding = portfolio.holdings.find(h => h.id === s.id)
    setShares(holding ? String(holding.shares) : '')
    setCost(holding?.cost == null ? '' : String(holding.cost))
  }
  return <div className="grid gap-4">
    {controls}
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <Metric label="Portfolio value" value={fullyPriced ? money(value) : 'Unavailable'} detail={fullyPriced ? 'Shares × latest saved closes' : money(value) + ' priced subtotal'} icon={BriefcaseBusiness} />
      <Metric label="Cost basis" value={invested == null ? 'Unavailable' : money(invested)} detail="Based on entered costs" icon={Network} />
      <Metric label="Previous-session change" value={day?.prior ? money(day.gain) : '—'} detail={day?.prior ? percent(day.gain / day.prior) : 'Needs comparable closes for every holding'} icon={Activity} />
      <Metric label="Change versus cost" value={invested && fullyPriced ? percent(value / invested - 1) : '—'} detail="Excludes fees, taxes and dividends" icon={ChartNoAxesCombined} />
    </div>
    <section className={card}>
      <CardHead title="Your holdings" subtitle={`NSE ${coverage.venue_end.NSE} · BSE ${coverage.venue_end.BSE} · Unadjusted prices`}>
        <button type="button" className={secondary} disabled={!portfolio.holdings.length} onClick={() => exportCsv('ripplerisk-exchange-holdings', [
          ['ISIN', 'Symbol', 'Shares', 'Cost per share', 'Quote venue', 'Quote date', 'Close', 'Market value'],
          ...portfolio.holdings.map(h => { const s = byId.get(h.id); return [h.id, s?.symbol ?? '', h.shares, h.cost ?? null, s?.quoteVenue ?? '', quoteDate(s), s?.price ?? null, values[h.id] ?? null] }),
        ])}><Download size={16} /> Export holdings</button>
      </CardHead>
      <div className="divide-y divide-line px-5 pb-4">
        {!portfolio.holdings.length && <p className="py-2 text-sm text-muted">Add an NSE or BSE stock to value your portfolio.</p>}
        {portfolio.holdings.map(h => {
          const s = byId.get(h.id)
          const n = values[h.id]
          return <article key={h.id} className="flex flex-wrap items-center gap-3 py-3 text-sm">
            <div className="min-w-0 flex-1">
              <button type="button" className="text-left font-semibold text-primary" disabled={!s} onClick={() => s && inspect(s)}>{s?.name ?? h.id}</button>
              <p className="text-muted">{h.shares} shares · {s?.quoteVenue && n != null ? `${s.quoteVenue} ${quoteDate(s)} · ${quoteMoney(s.price!)}` : 'Valuation unavailable'}</p>
            </div>
            <strong>{n == null ? '—' : money(n)}</strong>
            <button type="button" className={secondary} disabled={!s} onClick={() => s && choose(s)}>Edit<span className="sr-only"> {s?.symbol}</span></button>
            <button type="button" className={secondary} aria-label={`Remove ${s?.symbol ?? h.id}`} onClick={() => update(portfolio.holdings.filter(item => item.id !== h.id))}>Remove</button>
          </article>
        })}
      </div>
    </section>
    <form className={`${card} grid gap-4 p-5`} onSubmit={e => {
      e.preventDefault()
      if (!stock) return setNotice('Select a security from the search results.')
      const count = Number(shares), entryCost = cost ? Number(cost) : undefined
      if (!Number.isInteger(count) || count < 1 || count > 10_000_000) return setNotice('Enter a whole number of shares from 1 to 10,000,000.')
      if (entryCost !== undefined && (!Number.isFinite(entryCost) || entryCost <= 0 || entryCost > 1e7)) return setNotice('Enter a valid positive cost per share.')
      if (portfolio.holdings.length >= 100 && !portfolio.holdings.some(h => h.id === stock.id)) return setNotice('This portfolio supports up to 100 holdings.')
      update([...portfolio.holdings.filter(h => h.id !== stock.id), { id: stock.id, shares: count, cost: entryCost }])
      setNotice(stock.symbol + ' updated.')
    }}>
      <h2 className="text-lg font-semibold">Add or edit holding</h2>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="grid gap-1 text-sm">Find security<input className={control} type="search" placeholder="Company, symbol or ISIN" value={query} onChange={e => { setQuery(e.target.value); select('') }} /></label>
        <label className="grid gap-1 text-sm">Security<select className={control} required value={selected} onChange={e => { const next = byId.get(e.target.value); if (next) choose(next); else select('') }}>
          <option value="">Select a security</option>
          {stock && !matches.some(item => item.id === stock.id) && <option value={stock.id}>{stock.symbol} · {stock.name}</option>}
          {matches.map(s => <option key={s.id} value={s.id}>{s.symbol} · {s.name}</option>)}
        </select></label>
        <label className="grid gap-1 text-sm">Shares<input className={control} type="number" required min="1" max="10000000" step="1" value={shares} onChange={e => setShares(e.target.value)} /></label>
        <label className="grid gap-1 text-sm">Cost per share in INR (optional)<input className={control} type="number" min="0.01" max="10000000" step="0.01" value={cost} onChange={e => setCost(e.target.value)} /></label>
      </div>
      <div className="flex flex-wrap items-center gap-3"><button className={primary}>Update holding</button>{notice && <span role="status" className="text-sm text-muted">{notice}</span>}</div>
    </form>
  </div>
}
