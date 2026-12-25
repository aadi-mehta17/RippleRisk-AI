import { useId, useMemo, useRef, useState, type KeyboardEvent, type ReactNode } from 'react'
import { Activity, BriefcaseBusiness, ChartNoAxesCombined, Check, Download, Network, Search, X } from 'lucide-react'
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

export function holdingSuggestions(stocks: Equity[], query: string) {
  const term = query.trim().toLowerCase()
  if (!term) return []
  function rank(stock: Equity) {
    const symbol = stock.symbol.toLowerCase(), name = stock.name.toLowerCase()
    if ([symbol, stock.isin.toLowerCase(), stock.bseCode?.toLowerCase()].includes(term)) return 0
    if (name === term) return 1
    if (symbol.startsWith(term)) return 2
    if (name.startsWith(term)) return 3
    return 4
  }
  return searchStocks(stocks, term).sort((a, b) => rank(a) - rank(b)).slice(0, 30)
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
  const initialHolding = portfolio.holdings.find(h => h.id === initialStock?.id)
  const [query, setQuery] = useState(initialStock?.symbol ?? '')
  const [selected, select] = useState(initialStock?.id ?? '')
  const [shares, setShares] = useState(initialHolding ? String(initialHolding.shares) : '')
  const [cost, setCost] = useState(initialHolding?.cost == null ? '' : String(initialHolding.cost))
  const [notice, setNotice] = useState('')
  const [showSuggestions, setShowSuggestions] = useState(false)
  const [highlighted, setHighlighted] = useState(0)
  const searchId = useId()
  const listId = `${searchId}-suggestions`
  const searchInput = useRef<HTMLInputElement>(null)
  const shareInput = useRef<HTMLInputElement>(null)
  const byId = useMemo(() => new Map(stocks.map(s => [s.id, s])), [stocks])
  const matches = useMemo(() => holdingSuggestions(stocks, query), [stocks, query])
  const stock = byId.get(selected)
  const expanded = showSuggestions && !!query.trim() && !stock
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
    setShowSuggestions(false)
    setNotice('')
    const holding = portfolio.holdings.find(h => h.id === s.id)
    setShares(holding ? String(holding.shares) : '')
    setCost(holding?.cost == null ? '' : String(holding.cost))
    shareInput.current?.focus()
  }
  function changeQuery(value: string) {
    setQuery(value)
    select('')
    setHighlighted(0)
    setShowSuggestions(true)
    setNotice('')
  }
  function clearSelection() {
    changeQuery('')
    setShares('')
    setCost('')
  }
  function searchKey(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Escape') { setShowSuggestions(false); return }
    if (stock || !matches.length) return
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      const next = !expanded ? 0 : (highlighted + (event.key === 'ArrowDown' ? 1 : -1) + matches.length) % matches.length
      setShowSuggestions(true)
      setHighlighted(next)
      requestAnimationFrame(() => document.getElementById(`${listId}-${next}`)?.scrollIntoView({ block: 'nearest' }))
    } else if (event.key === 'Enter' && expanded) {
      event.preventDefault()
      const match = matches[highlighted] ?? matches[0]
      choose(match)
    }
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
      clearSelection()
      setNotice(stock.symbol + ' updated.')
      searchInput.current?.focus()
    }}>
      <h2 className="text-lg font-semibold">Add or edit holding</h2>
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="grid min-w-0 gap-1 text-sm sm:col-span-2">
          <label htmlFor={searchId}>Search for a stock</label>
          <div className="relative min-w-0">
            <Search size={18} className="pointer-events-none absolute left-3 top-3.5 text-muted" aria-hidden="true" />
            <input ref={searchInput} id={searchId} className={`${control} w-full pl-10 pr-10`} type="text" role="combobox" autoComplete="off" aria-autocomplete="list" aria-expanded={expanded} aria-controls={expanded ? listId : undefined} aria-activedescendant={expanded && matches[highlighted] ? `${listId}-${highlighted}` : undefined} placeholder="Search company name, ticker or ISIN" value={query} onChange={e => changeQuery(e.target.value)} onFocus={() => setShowSuggestions(true)} onBlur={() => setShowSuggestions(false)} onKeyDown={searchKey} />
            {query && <button type="button" className="absolute right-1.5 top-1.5 grid size-8 place-items-center rounded-md text-muted hover:bg-depth" aria-label="Clear stock search" onClick={() => { clearSelection(); searchInput.current?.focus() }}><X size={17} /></button>}
            {expanded && <div className="absolute inset-x-0 top-full z-20 mt-1 overflow-hidden rounded-lg border border-line bg-surface shadow-lg">
              <ul id={listId} role="listbox" aria-label="Matching stocks" className="max-h-72 overflow-y-auto">
                {matches.map((item, i) => <li key={item.id} id={`${listId}-${i}`} role="option" aria-selected={i === highlighted} className={`flex cursor-pointer items-center justify-between gap-3 border-b border-line px-3 py-2.5 last:border-0 ${i === highlighted ? 'bg-depth text-primary' : 'text-ink hover:bg-depth'}`} onMouseDown={e => e.preventDefault()} onMouseEnter={() => setHighlighted(i)} onClick={() => choose(item)}>
                  <span className="min-w-0"><strong className="block truncate">{item.name}</strong><span className="block text-xs text-muted">{item.symbol} · {item.exchanges.join(' / ')}{item.bseCode ? ` · ${item.bseCode}` : ''}</span></span>
                  <span className="shrink-0 text-right text-xs text-muted">{item.price == null ? 'No close' : quoteMoney(item.price)}</span>
                </li>)}
              </ul>
              {!matches.length && <p role="status" className="px-3 py-4 text-muted">No matching stocks. Try a different name or ticker.</p>}
            </div>}
          </div>
          {stock && <p className="flex items-center gap-1.5 text-xs text-muted" role="status"><Check size={15} className="shrink-0 text-gain" /><span className="min-w-0 wrap-anywhere">{stock.name} · {stock.exchanges.join(' / ')}</span></p>}
        </div>
        <label className="grid gap-1 text-sm">Shares<input ref={shareInput} className={control} type="number" required min="1" max="10000000" step="1" value={shares} onChange={e => setShares(e.target.value)} /></label>
        <label className="grid gap-1 text-sm">Cost per share in INR (optional)<input className={control} type="number" min="0.01" max="10000000" step="0.01" value={cost} onChange={e => setCost(e.target.value)} /></label>
      </div>
      <div className="flex flex-wrap items-center gap-3"><button className={primary}>{stock && portfolio.holdings.some(h => h.id === stock.id) ? 'Update holding' : 'Add holding'}</button>{notice && <span role="status" className="text-sm text-muted">{notice}</span>}</div>
    </form>
  </div>
}
