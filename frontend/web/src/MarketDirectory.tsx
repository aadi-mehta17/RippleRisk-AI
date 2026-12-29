import { useDeferredValue, useEffect, useId, useMemo, useRef, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUp, ArrowUpRight, ChartNoAxesColumn, Columns3, Download, Eye, ListFilter, Plus, Search, Star, X } from 'lucide-react'
import { Badge, CardHead, card, control, iconButton, primary, riskTone, secondary } from './dashboard-ui'
import { applyScreen, pct, plain, quoteMoney, riskLevel, searchStocks, watchKey, type Condition, type ScreenField, type Stock } from './market-service'
import { marketMode } from './market-api'
import { equity, request, type Coverage, type Equity } from './local'
import type { Exchange } from './contracts'

export const mutedLink = 'inline-flex min-h-11 items-center gap-2 rounded-md text-sm font-semibold text-primary hover:underline'
export const movement = (n: number | null) => n === null ? 'text-muted' : n < 0 ? 'text-risk' : n > 0 ? 'text-gain' : 'text-muted'
export const cap = (n: number | null) => n === null ? '—' : n >= 100000 ? `₹${plain.format(n / 100000)} Lakh Cr` : `₹${plain.format(n)} Cr`
export const metric = (n: number | null, format: (n: number) => string = n => plain.format(n)) => n === null ? '—' : format(n)
export function RiskBadge({ value }: { value: number | null }) {
  return value === null ? <span className="text-muted" title="No supported risk score">—</span> : <span className={`inline-flex rounded px-2 py-1 text-xs leading-snug font-semibold ${riskTone(value)}`}>{riskLevel(value)} · {value}</span>
}
function CompanyPreview({ stock }: { stock: Stock }) {
  return <><p className="text-sm text-muted">{stock.symbol} · {stock.quoteVenue !== undefined ? stock.quoteVenue ? `${stock.quoteVenue} saved close` : 'No close in latest session' : marketMode === 'demo' || stock.pilotId ? 'Demo snapshot' : 'Catalog snapshot'}</p>
    <dl className="mt-2 grid grid-cols-[auto_1fr] items-center gap-2 text-sm"><dt>Price</dt><dd className="text-right font-semibold">{metric(stock.price, quoteMoney)}</dd><dt>Change</dt><dd className={`text-right ${movement(stock.move)}`}>{metric(stock.move, pct)}</dd><dt>Risk</dt><dd className="text-right">{stock.risk === null ? 'Unavailable' : <RiskBadge value={stock.risk} />}</dd></dl></>
}
export function Sparkline({ values, negative = false, label = 'Price trend' }: { values: number[]; negative?: boolean; label?: string }) {
  if (values.length < 2) return <span className="text-muted">—</span>
  const min = Math.min(...values), range = Math.max(...values) - min || 1
  return <svg viewBox="0 0 100 24" role="img" aria-label={label} className={`block h-6 w-full max-w-24 ${negative ? 'text-risk' : 'text-gain'}`} preserveAspectRatio="none"><polyline points={values.map((n, i) => `${i * 100 / (values.length - 1)},${22 - (n - min) * 20 / range}`).join(' ')} fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" vectorEffect="non-scaling-stroke" /></svg>
}
export function Field({ name, children }: { name: string; children: ReactNode }) {
  return <label className="grid min-w-0 gap-1.5 text-sm font-medium text-muted">{name}{children}</label>
}
export function Select({ value, set, options, label }: { value: string; set: (value: string) => void; options: readonly string[]; label: string }) {
  return <Field name={label}><select className={control} value={value} onChange={e => set(e.target.value)}>{options.map(option => <option key={option}>{option}</option>)}</select></Field>
}
export function exportCsv(name: string, rows: (number | string | null)[][]) {
  const content = rows.map(row => row.map(x => x === null ? '' : typeof x === 'number' ? String(x) : `"${(/^[\s\uFEFF]*[=+\-@]|^[\t\r\n]/.test(x) ? "'" + x : x).replaceAll('"', '""')}"`).join(',')).join('\r\n')
  const url = URL.createObjectURL(new Blob(['\uFEFF', content], { type: 'text/csv;charset=utf-8' }))
  const anchor = document.createElement('a'); anchor.href = url; anchor.download = `${name}.csv`; anchor.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
const exchangeOptions = ['All exchanges', 'NSE', 'BSE', 'Dual listed']
export const exchangeMatch = (stock: Stock, value: string) => value === 'All exchanges' || (value === 'Dual listed' ? stock.exchanges.length > 1 : stock.exchanges.some(e => e === value))
export type TableActions = { open: (s: Stock) => void; watch: string[]; toggleWatch: (id: string) => void; add: (id: string) => void; comparisonUniverse: Stock[]; setCompare: (ids: string[]) => void; liveQuotes?: boolean }
const columns = ['Price', 'Change', 'Exchange', 'Sector', 'Market cap', 'Volume', 'Risk', 'Volatility', '7-session trend']
const sortKeys = { Price: 'price', Change: 'move', 'Market cap': 'capCr', Volume: 'volume', Risk: 'risk', Volatility: 'volatility' } as const
type Sort = 'Company' | keyof typeof sortKeys
const sortable = (c: string): c is Sort => c === 'Company' || c in sortKeys
const defaultColumns = columns.filter(c => c !== 'Volume' && c !== 'Volatility')
function Highlight({ text, query }: { text: string; query: string }) {
  const i = query && text.toLowerCase().indexOf(query.toLowerCase())
  return typeof i !== 'number' || i < 0 ? text : <>{text.slice(0, i)}<mark className="rounded-sm bg-selected text-primary">{text.slice(i, i + query.length)}</mark>{text.slice(i + query.length)}</>
}

export function StockTable({ stocks, actions, query = '', label = 'Securities', compare: selected, source }: { stocks: Stock[]; actions: TableActions; query?: string; label?: string; compare: string[]; source?: string }) {
  const [sort, setSort] = useState<{ key: Sort; asc: boolean }>({ key: 'Company', asc: true })
  const [page, setPage] = useState(0)
  const [size, setSize] = useState(10)
  const availableColumns = source ? columns.filter(c => c !== 'Market cap' && c !== 'Risk') : columns
  const [visible, setVisible] = useState(() => source ? availableColumns : defaultColumns)
  const [status, setStatus] = useState('')
  const dialog = useRef<HTMLDialogElement>(null)
  const compareTitle = useId()
  const previewDialog = useRef<HTMLDialogElement>(null)
  const [preview, setPreview] = useState<Stock>()
  const [peek, setPeek] = useState<{ stock: Stock; x: number; y: number; flip: boolean }>()
  const scrollBox = useRef<HTMLDivElement>(null)
  const [edges, setEdges] = useState({ left: false, right: false })
  function updateEdges() {
    const element = scrollBox.current
    if (element) setEdges({ left: element.scrollLeft > 1, right: element.scrollLeft + element.clientWidth < element.scrollWidth - 1 })
  }
  useEffect(() => {
    const element = scrollBox.current
    if (!element) return
    const observer = new ResizeObserver(updateEdges)
    observer.observe(element)
    if (element.firstElementChild) observer.observe(element.firstElementChild)
    return () => observer.disconnect()
  }, [stocks, visible])
  useEffect(() => {
    if (!peek) return
    const hide = () => setPeek(undefined)
    window.addEventListener('scroll', hide, true)
    window.addEventListener('resize', hide)
    window.addEventListener('keydown', hide)
    return () => { window.removeEventListener('scroll', hide, true); window.removeEventListener('resize', hide); window.removeEventListener('keydown', hide) }
  }, [peek])
  function showPeek(stock: Stock, target: HTMLElement) {
    const rect = target.getBoundingClientRect()
    setPeek({ stock, x: Math.max(8, Math.min(rect.left, window.innerWidth - 280)), y: rect.bottom + 176 > window.innerHeight ? rect.top - 6 : rect.bottom + 6, flip: rect.bottom + 176 > window.innerHeight })
  }
  useEffect(() => { setPage(0); setStatus('') }, [stocks, size])
  const sorted = useMemo(() => [...stocks].sort((a, b) => {
    if (sort.key === 'Company') return a.name.localeCompare(b.name) * (sort.asc ? 1 : -1)
    const av = a[sortKeys[sort.key]], bv = b[sortKeys[sort.key]]
    return av === null ? bv === null ? 0 : 1 : bv === null ? -1 : (av - bv) * (sort.asc ? 1 : -1)
  }), [stocks, sort])
  const pages = Math.max(1, Math.ceil(stocks.length / size)), activePage = Math.min(page, pages - 1)
  const rows = sorted.slice(activePage * size, (activePage + 1) * size)
  const [liveEnabled, setLiveEnabled] = useState(true)
  const [live, setLive] = useState<{ key: string; items: { key: string; price: number; traded_at: string | null }[]; source: string; error?: string }>()
  const listingKey = JSON.stringify(rows.flatMap(stock => stock.isin ? stock.exchanges.map(venue => ({ venue, isin: stock.isin })) : []))
  useEffect(() => {
    if (!source || !actions.liveQuotes || !liveEnabled || listingKey === '[]') return
    const abort = new AbortController()
    let timer: number | undefined
    async function refresh() {
      try {
        const snapshot = await request<{ items: { key: string; price: number; traded_at: string | null }[]; source: string }>('provider/quotes/batch', { listings: JSON.parse(listingKey) }, 'POST', abort.signal)
        if (!abort.signal.aborted) setLive({ key: listingKey, ...snapshot })
      } catch (error) {
        if (!abort.signal.aborted) setLive({ key: listingKey, items: [], source: '', error: error instanceof Error ? error.message : 'Live quote request failed.' })
      } finally {
        if (!abort.signal.aborted) timer = window.setTimeout(refresh, 30000)
      }
    }
    void refresh()
    return () => { abort.abort(); window.clearTimeout(timer) }
  }, [listingKey, actions.liveQuotes, source, liveEnabled])
  const quotes = new Map(liveEnabled && live?.key === listingKey ? live.items.map(item => [item.key, item]) : [])
  const compared = selected.flatMap(id => {
    const found = stocks.find(stock => stock.id === id) ?? actions.comparisonUniverse.find(stock => stock.id === id)
    return found ? [found] : []
  })
  const toggle = (stock: Stock) => actions.setCompare(selected.includes(stock.id) ? selected.filter(id => id !== stock.id) : [...selected, stock.id].slice(0, 4))
  function sortHead(c: string) {
    if (!sortable(c)) return <span>{c}</span>
    return <button onClick={() => { setSort(old => old.key === c ? { key: c, asc: !old.asc } : { key: c, asc: c === 'Company' }); setPage(0) }} className="inline-flex min-h-11 items-center gap-1 text-left hover:text-primary">{c}{sort.key === c && (sort.asc ? <ArrowUp size={13} /> : <ArrowDown size={13} />)}</button>
  }
  return <section className={card}>
    <CardHead title={label} subtitle={`${plain.format(stocks.length)} ${stocks.length === 1 ? 'result' : 'results'} · ${source ?? (marketMode === 'demo' ? 'Illustrative dataset' : 'Connected catalog')}`}>
      <div className="flex flex-wrap gap-2">
        <button className={secondary} disabled={compared.length < 2} onClick={() => dialog.current?.showModal()}>Compare ({compared.length})</button>
        <details className="relative"><summary className={`${secondary} list-none`}><Columns3 size={16} /> Columns</summary><fieldset className="absolute top-full right-0 z-30 mt-1 min-w-[172px] rounded-lg border border-line bg-surface p-2 shadow-lg"><legend className="sr-only">Visible columns</legend>{availableColumns.map(c => <label key={c} className="flex min-h-11 cursor-pointer items-center gap-2 px-2 text-sm hover:bg-depth"><input type="checkbox" checked={visible.includes(c)} onChange={() => setVisible(v => v.includes(c) ? v.filter(col => col !== c) : [...v, c])} className="accent-primary" /> {c}</label>)}</fieldset></details>
        <button className={secondary} disabled={!stocks.length} onClick={() => {
          if (source) {
            exportCsv('ripplerisk-stock-results', [
              ['Company', 'Symbol', 'ISIN', 'Listing exchanges', 'Quote exchange', 'Sector', 'Close (INR)', 'Change (%)', 'Volume', 'Snapshot'],
              ...sorted.map(s => [s.name, s.symbol, s.isin ?? '', s.exchanges.join(' / '), s.quoteVenue ?? '', s.sector, s.price, s.move === null ? null : +(s.move * 100).toFixed(2), s.volume, source]),
            ])
          } else exportCsv('ripplerisk-stock-results', [['Company', 'Symbol', 'Exchange', 'Sector', 'Price (INR)', 'Change (%)', 'Market cap (Cr)', 'Volume', 'Risk score'], ...sorted.map(s => [s.name, s.symbol, s.exchanges.join(' / '), s.sector, s.price, s.move === null ? null : +(s.move * 100).toFixed(2), s.capCr, s.volume, s.risk])])
          setStatus(`Downloaded ${sorted.length} results.`)
        }}><Download size={16} /> Export CSV</button>
      </div>
    </CardHead>
    {compared.length > 0 && <div className="flex flex-wrap items-center gap-2 border-t border-line px-4 py-2 text-sm sm:px-5"><span className="text-muted">{compared.length === 1 ? 'Select one more security to compare' : 'Comparison selection'}</span>{compared.map(s => <button key={s.id} className={`${secondary} font-mono`} onClick={() => toggle(s)} aria-label={`Remove ${s.symbol} from comparison`}>{s.symbol}<X size={14} /></button>)}<button className={mutedLink} onClick={() => actions.setCompare([])}>Clear all</button></div>}
    {status && <p role="status" className="px-5 pb-3 text-sm text-gain">{status}</p>}
    {source && actions.liveQuotes === false && <p role="status" className="mx-4 mb-3 rounded-lg border border-line bg-depth p-3 text-sm text-muted"><strong className="text-ink">Live quotes unavailable.</strong> No quote provider is configured for this dashboard. Prices below are saved exchange closing prices, not live market prices.</p>}
    {source && actions.liveQuotes && <div className="flex flex-wrap items-center gap-3 px-4 pb-3 text-sm text-muted"><label className="flex items-center gap-2"><input type="checkbox" checked={liveEnabled} onChange={e => setLiveEnabled(e.target.checked)} className="accent-primary" /> Current quotes</label><span>{liveEnabled ? live?.key === listingKey ? live.error || `${live.source} · Snapshots refresh every 30 seconds for visible listings; check trade timestamps` : 'Fetching current quotes…' : 'Saved closing prices'}</span><p>Provider quotes appear below saved closes. Screening, sorting and portfolio valuations still use the saved archive.</p></div>}
    {!rows.length ? <p className="border-t border-line p-6 text-sm text-muted" role="status">No securities match these filters. Try widening the filters or clearing your search.</p> : <>
      <p className="border-t border-line bg-depth px-4 py-2 text-sm text-muted xl:hidden">Scroll the table to see all selected columns.</p>
      <div className="relative">
      <div ref={scrollBox} onScroll={updateEdges} tabIndex={0} aria-label="Scrollable stock results" role="region" className="max-h-[min(560px,70dvh)] overflow-auto overscroll-x-contain border-y border-line">
        <table className="stock-results-table w-full text-left text-sm">
          <thead className="sticky top-0 z-10 bg-depth text-muted"><tr>
            <th className="sticky left-0 z-10 w-11 bg-depth" scope="col"><span className="sr-only">Compare</span></th>
            <th className={`sticky left-11 z-10 bg-depth px-3 whitespace-nowrap ${edges.left ? 'shadow-[5px_0_8px_-5px_#0c243170]' : ''}`} scope="col" aria-sort={sort.key === 'Company' ? sort.asc ? 'ascending' : 'descending' : undefined}>{sortHead('Company')}</th>
            {columns.filter(c => visible.includes(c)).map(c => <th key={c} scope="col" aria-sort={sort.key === c ? sort.asc ? 'ascending' : 'descending' : undefined} className={`px-3 py-1 whitespace-nowrap ${sortable(c) ? 'text-right' : ''}`}>{sortHead(c)}</th>)}
            <th scope="col" className="px-2"><span className="sr-only">Watchlist</span></th>
          </tr></thead>
          <tbody className="divide-y divide-line">{rows.map(s => {
            const id = watchKey(s), watched = actions.watch.includes(id)
            const pin = selected.includes(s.id) ? 'bg-selected' : 'bg-surface group-focus-within:bg-depth group-hover:bg-depth'
            return <tr key={s.id} className={`group ${selected.includes(s.id) ? 'bg-selected' : 'hover:bg-depth focus-within:bg-depth'}`}>
              <td className={`sticky left-0 z-[2] ${pin}`}><label className="grid min-h-11 w-11 cursor-pointer place-items-center"><input type="checkbox" aria-label={`Select ${s.symbol} for comparison`} checked={selected.includes(s.id)} disabled={!selected.includes(s.id) && selected.length >= 4} onChange={() => toggle(s)} className="size-4 accent-primary" /></label></td>
              <th scope="row" className={`sticky left-11 z-[2] min-w-[108px] max-w-[13rem] px-2 text-left ${pin} ${edges.left ? 'shadow-[5px_0_8px_-5px_#0c243170]' : ''}`}><button onClick={() => { setPeek(undefined); actions.open(s) }} onPointerEnter={e => { if (e.pointerType === 'mouse') showPeek(s, e.currentTarget) }} onPointerLeave={() => setPeek(undefined)} onFocus={e => { if (e.currentTarget.matches(':focus-visible')) showPeek(s, e.currentTarget) }} onBlur={() => setPeek(undefined)} className="flex min-h-11 items-center gap-2 text-left hover:text-primary"><span className="hidden size-8 shrink-0 place-items-center rounded-md bg-selected text-xs font-semibold text-primary xl:grid">{s.symbol.slice(0, 2)}</span><span><strong className="block wrap-anywhere"><Highlight text={s.name} query={query.trim()} /></strong><span className="text-sm font-normal text-muted"><Highlight text={s.symbol} query={query.trim()} /></span></span></button></th>
              {visible.includes('Price') && <td className="px-3 text-right font-mono font-medium whitespace-nowrap">{metric(s.price, quoteMoney)}{s.quoteVenue && <span className="block text-xs text-muted">{s.quoteVenue} close</span>}{source && actions.liveQuotes && liveEnabled && live?.key === listingKey && s.exchanges.map(venue => { const item = quotes.get(`${venue}_EQ|${s.isin}`); return <span key={venue} className="block text-xs text-muted" title={item?.traded_at ? new Date(item.traded_at).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' }) + ' IST' : 'Update time unavailable'}>{venue} {item ? quoteMoney(item.price) : 'unavailable'}</span> })}</td>}
              {visible.includes('Change') && <td className={`px-3 text-right font-mono font-medium whitespace-nowrap ${movement(s.move)}`}>{metric(s.move, pct)}</td>}
              {visible.includes('Exchange') && <td className="px-3 whitespace-nowrap"><Badge>{s.exchanges.join(' / ')}</Badge></td>}
              {visible.includes('Sector') && <td className="px-3 text-muted">{s.sector}</td>}
              {visible.includes('Market cap') && <td className="px-3 text-right whitespace-nowrap">{cap(s.capCr)}</td>}
              {visible.includes('Volume') && <td className="px-3 text-right whitespace-nowrap">{metric(s.volume)}</td>}
              {visible.includes('Risk') && <td className="px-3 text-right whitespace-nowrap"><RiskBadge value={s.risk} /></td>}
              {visible.includes('Volatility') && <td className="px-3 text-right whitespace-nowrap" title={source ? 'Annualized raw close volatility over the last 60 trading sessions. Corporate actions may affect this figure.' : 'Annualized historical volatility'}>{metric(s.volatility,pct)}</td>}
              {visible.includes('7-session trend') && <td className="min-w-[108px] px-3"><Sparkline values={s.trend ?? s.history.slice(-7).map(p => p.close)} negative={(s.move ?? 0) < 0} label={`${s.symbol} 7-session trend`} /></td>}
              <td className="px-1"><div className="flex"><button className="grid size-11 place-items-center rounded-md text-primary hover:bg-selected" title="Toggle primary watchlist" aria-label={`${watched ? 'Remove' : 'Watch'} ${s.symbol}`} aria-pressed={watched} onClick={() => actions.toggleWatch(id)}><Star size={17} fill={watched ? 'currentColor' : 'none'} /></button><button className="grid size-11 place-items-center rounded-md text-primary hover:bg-selected [@media(hover:hover)]:opacity-0 group-focus-within:opacity-100 group-hover:opacity-100" aria-label={`Preview ${s.name}`} onClick={() => { setPreview(s); setPeek(undefined); previewDialog.current?.showModal() }}><Eye size={17} /></button></div></td>
            </tr>
          })}</tbody>
        </table>
      </div>
      {edges.right && <div aria-hidden="true" className="pointer-events-none absolute inset-y-0 right-0 w-3 bg-linear-to-l from-ink/15 to-transparent" />}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-sm text-muted">
        <span role="status">{activePage * size + 1}–{activePage * size + rows.length} of {plain.format(stocks.length)} · Page {activePage + 1} of {pages}</span>
        <div className="flex flex-wrap items-center gap-2"><select className={control} aria-label="Rows per page" value={size} onChange={e => setSize(Number(e.target.value))}>{[10, 25, 50].map(n => <option value={n} key={n}>{n} rows</option>)}</select><button className={iconButton} aria-label="Previous page" disabled={activePage === 0} onClick={() => setPage(activePage - 1)}><ArrowLeft size={16} /></button><button className={iconButton} aria-label="Next page" disabled={activePage >= pages - 1} onClick={() => setPage(activePage + 1)}><ArrowRight size={16} /></button></div>
      </div>
    </>}
    {peek && createPortal(<div aria-hidden="true" className={`pointer-events-none fixed z-40 w-[17rem] rounded-xl border border-line bg-surface p-3 text-ink shadow-xl ${peek.flip ? '-translate-y-full' : ''}`} style={{ left: peek.x, top: peek.y }}><strong className="mb-1 block">{peek.stock.name}</strong><CompanyPreview stock={peek.stock} /></div>, document.body)}
    <dialog ref={previewDialog} aria-label="Company preview" className="fixed inset-0 m-auto w-[calc(100%-2rem)] max-w-sm rounded-xl border border-line bg-surface p-4 text-ink shadow-xl backdrop:bg-black/55">
      {preview && <><div className="mb-2 flex items-center justify-between gap-2"><h2 className="text-lg font-semibold">{preview.name}</h2><button autoFocus className={iconButton} aria-label="Close company preview" onClick={() => previewDialog.current?.close()}><X size={17} /></button></div><CompanyPreview stock={preview} /><button className={`${primary} mt-4`} onClick={() => { previewDialog.current?.close(); actions.open(preview) }}>Open stock research <ArrowUpRight size={15} /></button></>}
    </dialog>
    <dialog ref={dialog} aria-labelledby={compareTitle} className="fixed inset-0 m-auto max-h-[85dvh] w-[calc(100%-2rem)] max-w-2xl overflow-auto rounded-xl border border-line bg-surface text-ink shadow-xl backdrop:bg-black/55">
      <div className="flex items-center justify-between gap-2 border-b border-line p-4"><h2 className="text-xl font-semibold" id={compareTitle}>Compare selected stocks</h2><button className={iconButton} aria-label="Close comparison" onClick={() => dialog.current?.close()}><X size={18} /></button></div>
      <div className="grid gap-3 p-4 sm:grid-cols-2">{compared.map(s => <article key={s.id} className="rounded-lg bg-depth p-3 text-sm"><button onClick={() => { dialog.current?.close(); actions.open(s) }} className={mutedLink}>{s.name}<ArrowUpRight size={15} /></button><p className="text-muted">{s.sector} · {s.symbol}{s.quoteVenue ? ` · ${s.quoteVenue} close` : ''}</p><dl className="mt-2 grid grid-cols-2 gap-2">{[['Price', metric(s.price, quoteMoney)], ['Change', metric(s.move, pct)], ['Market cap', cap(s.capCr)], ['Risk score', metric(s.risk)]].map(([name, value]) => <div key={name}><dt className="text-muted">{name}</dt><dd className="font-semibold">{value}</dd></div>)}</dl></article>)}</div>
    </dialog>
  </section>
}

type BrowseProps = { stocks: Stock[]; actions: TableActions; compare: string[]; coverage?: Coverage }
const base = { exchange: 'All exchanges', sector: 'All sectors', industry: 'All industries', status: 'All records', risk: 'Any risk', coverage: 'Any coverage', capitalization: 'Any size', price: '' }
const values = (stocks: Stock[], field: 'sector' | 'industry') => [...new Set(stocks.map(s => s[field]))].sort()
export function StockExplorer({ stocks, actions, compare, coverage }: BrowseProps) {
  const [query, setQuery] = useState('')
  const [filters, setFilters] = useState(base)
  const term = useDeferredValue(query)
  const f = (key: keyof typeof base) => (value: string) => setFilters(filters => ({ ...filters, [key]: value, ...(key === 'sector' ? { industry: base.industry } : {}) }))
  const sectors = values(stocks, 'sector')
  const industries = values(stocks.filter(s => filters.sector === 'All sectors' || s.sector === filters.sector), 'industry')
  const advancedCount = Object.entries(filters).filter(([key, value]) => value !== base[key as keyof typeof base] && !['exchange', 'sector'].includes(key)).length
  const filtered = useMemo(() => searchStocks(stocks, term).map(s =>
    coverage && (filters.exchange === 'NSE' || filters.exchange === 'BSE') ? equity(s as Equity, filters.exchange) : s
  ).filter(s => (
    exchangeMatch(s, filters.exchange) && (filters.sector === base.sector || filters.sector === s.sector) &&
    (filters.industry === base.industry || filters.industry === s.industry) && (filters.status === base.status || filters.status === s.status) &&
    (filters.risk === base.risk || (filters.risk === 'Unavailable' ? s.risk === null : s.risk !== null && riskLevel(s.risk) === filters.risk)) &&
    (filters.coverage === base.coverage || (filters.coverage === 'Price history' ? (s.price_days ?? s.history.length) > 0 : (s.price_days ?? s.history.length) === 0)) &&
    (filters.capitalization === base.capitalization || (s.capCr !== null && (filters.capitalization === '₹1 Lakh Cr and above' ? s.capCr >= 100000 : s.capCr < 100000))) &&
    (!filters.price || (s.price !== null && s.price <= Number(filters.price)))
  )), [stocks, term, filters, coverage])
  return <div className="grid gap-4">
    <section className={`${card} p-4 sm:p-5`}><div className="flex flex-wrap items-end gap-3">
      <div className="min-w-0 flex-[2_1_250px]"><Field name="Search securities"><span className={`${control} flex items-center gap-2`}><Search size={17} className="shrink-0 text-muted" /><input className="min-w-0 flex-1 bg-transparent placeholder:text-muted" placeholder="Name, ticker, BSE code or ISIN" type="search" value={query} onChange={e => setQuery(e.target.value)} /></span></Field></div>
      <div className="min-w-0 flex-[1_1_135px]"><Select label="Exchange" value={filters.exchange} set={f('exchange')} options={exchangeOptions} /></div>
      <div className="min-w-0 flex-[1_1_135px]"><Select label="Sector" value={filters.sector} set={f('sector')} options={['All sectors', ...sectors]} /></div>
      <button className={secondary} onClick={() => { setQuery(''); setFilters(base) }}>Reset filters</button>
    </div>
      <details className="mt-2"><summary className={`${mutedLink} list-none`}><ListFilter size={16} /> More filters{advancedCount > 0 && <Badge>{advancedCount} active</Badge>}</summary><div className="grid gap-3 border-t border-line pt-3 sm:grid-cols-2 xl:grid-cols-3">
        <Select label="Industry" value={filters.industry} set={f('industry')} options={['All industries', ...industries]} /><Select label="Listing status" value={filters.status} set={f('status')} options={['All records', 'Active', 'SME', 'Suspended']} />
        {!coverage && <Select label="Risk level" value={filters.risk} set={f('risk')} options={['Any risk', 'Very low', 'Low', 'Moderate', 'High', 'Very high', 'Unavailable']} />}<Select label="Data availability" value={filters.coverage} set={f('coverage')} options={['Any coverage', 'Price history', 'Missing history']} />
        {!coverage && <Select label="Market cap" value={filters.capitalization} set={f('capitalization')} options={['Any size', '₹1 Lakh Cr and above', 'Below ₹1 Lakh Cr']} />}<Field name="Maximum price (₹)"><input className={control} type="number" min="0" value={filters.price} onChange={e => f('price')(e.target.value)} placeholder="No limit" /></Field>
      </div></details>
    </section>
    <StockTable stocks={filtered} actions={actions} query={term} compare={compare} source={coverage ? `NSE ${coverage.venue_end.NSE} · BSE ${coverage.venue_end.BSE} · Unadjusted closes` : undefined} />
  </div>
}

export type SavedScreen = { name: string; conditions: Condition[]; join: 'AND' | 'OR'; sector?: string; industry?: string }
const rules: Record<ScreenField, string> = { capCr: 'Market cap (Cr)', price: 'Price (₹)', revenueGrowth: 'Revenue growth (%)', profitGrowth: 'Profit growth (%)', pe: 'P/E', pb: 'P/B', roe: 'ROE (%)', debt: 'Debt to equity', yield: 'Dividend yield (%)', volatility: 'Volatility (%)', volume: 'Trading volume', risk: 'Risk score' }
const condition = (field: ScreenField, limit: string, op: Condition['op'] = 'gte'): Condition => ({ field, limit, op })
const presets: SavedScreen[] = [
  ['Large cap', [condition('capCr','100000')]], ['High growth', [condition('revenueGrowth','16'), condition('profitGrowth','12')]], ['Low volatility', [condition('volatility','18','lte')]], ['High dividend', [condition('yield','3')]], ['Strong fundamentals', [condition('roe','20'), condition('debt','1','lte')]], ['Low debt', [condition('debt','.5','lte')]], ['High risk (pilot)', [condition('risk','60')]],
].map(([name, conditions]) => ({ name, conditions, join: 'AND' })) as SavedScreen[]
const exchangePresets: SavedScreen[] = [
  { name: 'All traded stocks', conditions: [], join: 'AND' },
  { name: 'Volume ≥ 100,000', conditions: [condition('volume','100000')], join: 'AND' },
  { name: 'Close ≤ ₹500', conditions: [condition('price','500','lte')], join: 'AND' },
]
export function StockScreener({ stocks, actions, compare, saved, save, coverage }: BrowseProps & { saved: SavedScreen[]; save: (items: SavedScreen[]) => void }) {
  const availablePresets = coverage ? exchangePresets : presets
  const availableRules = coverage ? { price: rules.price, volume: rules.volume } : rules
  const [venue, setVenue] = useState<Exchange>('NSE')
  const [conditions, setConditions] = useState<Condition[]>(availablePresets[0].conditions)
  const screenedStocks = useMemo(() => coverage
    ? (stocks as Equity[]).filter(stock => stock.quotes[venue]).map(stock => equity(stock, venue))
    : stocks, [stocks, venue, coverage])
  const [join, setJoin] = useState<SavedScreen['join']>('AND')
  const [name, setName] = useState('')
  const [sector, setSector] = useState('All sectors')
  const [industry, setIndustry] = useState('All industries')
  const [notice, setNotice] = useState('')
  const filtered = useMemo(() => applyScreen(screenedStocks.filter(s => (sector === 'All sectors' || s.sector === sector) && (industry === 'All industries' || s.industry === industry)), conditions, join), [screenedStocks, sector, industry, conditions, join])
  const edit = (i: number, patch: Partial<Condition>) => setConditions(list => list.map((c, j) => i === j ? { ...c, ...patch } : c))
  function loadScreen(screen: SavedScreen) { setConditions(screen.conditions); setJoin(screen.join); setSector(screen.sector ?? 'All sectors'); setIndustry(screen.industry ?? 'All industries'); setNotice(`Loaded ${screen.name}.`) }
  return <div className="grid gap-4"><section className={card}><CardHead title="Screen builder" subtitle="Compare metrics against thresholds. Missing data never matches a numeric condition." />
    <div className="grid gap-4 px-4 pb-4 sm:px-5">
      <div className="rounded-md bg-depth p-3"><p className="mb-2 text-sm font-semibold">Start from a preset</p><div className="flex flex-wrap gap-2">{availablePresets.map(screen => <button className={secondary} aria-pressed={screen.conditions === conditions && screen.join === join && sector === 'All sectors' && industry === 'All industries'} key={screen.name} onClick={() => loadScreen(screen)}>{screen.name}</button>)}</div></div>
      {!!saved.length && <div><h3 className="mb-2 text-sm font-semibold">Saved this session</h3><ul className="flex flex-wrap gap-2">{saved.map(screen => <li key={screen.name} className="flex gap-1"><button className={secondary} onClick={() => loadScreen(screen)}>{screen.name}</button><button className={iconButton} aria-label={`Delete saved screen ${screen.name}`} onClick={() => { save(saved.filter(item => item.name !== screen.name)); setNotice(`Deleted ${screen.name}.`) }}><X size={15} /></button></li>)}</ul></div>}
      <div className="grid gap-2 sm:grid-cols-3">{coverage && <Select label="Quote exchange" value={venue} options={['NSE', 'BSE']} set={value => { setVenue(value as Exchange); setSector('All sectors'); setIndustry('All industries') }} />}<Select label="Sector" value={sector} options={['All sectors', ...values(screenedStocks, 'sector')]} set={value => { setSector(value); setIndustry('All industries') }} /><Select label="Industry" value={industry} options={['All industries', ...values(screenedStocks.filter(s => sector === 'All sectors' || s.sector === sector), 'industry')]} set={setIndustry} /><Select label="Match conditions" value={join} options={['AND', 'OR']} set={x => setJoin(x as SavedScreen['join'])} /></div>
      {conditions.length ? <ol className="grid gap-2">{conditions.map((c, index) => <li className="grid grid-cols-[minmax(0,1fr)_auto] items-end gap-2 rounded-md border border-line bg-depth p-3 max-sm:[&>label:not(:nth-of-type(3))]:col-span-2 sm:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_minmax(0,1fr)_auto]" key={index}>
        <Field name="Metric"><select className={control} value={c.field} onChange={e => edit(index, { field: e.target.value as ScreenField })}>{Object.entries(availableRules).map(([k, label]) => <option key={k} value={k}>{label}</option>)}</select></Field>
        <Field name="Rule"><select className={control} value={c.op} onChange={e => edit(index, { op: e.target.value as Condition['op'] })}><option value="gte">At least</option><option value="lte">At most</option></select></Field>
        <Field name="Value"><input className={control} type="number" step="any" value={c.limit} onChange={e => edit(index, { limit: e.target.value })} /></Field>
        <button className={iconButton} aria-label={`Remove condition ${index + 1}`} onClick={() => setConditions(list => list.filter((_, i) => i !== index))}><X size={17} /></button>
      </li>)}</ol> : <p className="rounded-lg bg-depth p-3 text-sm text-muted">No numeric conditions. All stocks that match the sector and industry are shown.</p>}
      <div className="flex flex-wrap items-end gap-2"><button className={secondary} onClick={() => setConditions(list => [...list, condition('price','')])}><Plus size={17} /> Add condition</button><button className={secondary} onClick={() => { setConditions([]); setJoin('AND'); setSector('All sectors'); setIndustry('All industries'); setNotice('Filters reset.') }}>Reset</button>
        <form className="flex flex-wrap items-end gap-2" onSubmit={e => { e.preventDefault(); if (!name.trim() || conditions.some(c => !c.limit.trim() || !Number.isFinite(Number(c.limit)))) { setNotice('Enter a name and a value for every condition.'); return } save([...saved.filter(s => s.name.toLowerCase() !== name.trim().toLowerCase()), { name: name.trim(), conditions, join, sector, industry }]); setNotice(`Saved ${name.trim()} for this session.`); setName('') }}>
          <Field name="Screen name"><input className={control} value={name} onChange={e => setName(e.target.value)} maxLength={28} /></Field><button className={primary}>Save screen</button>
        </form></div>{notice && <p className="text-sm text-primary" role="status">{notice}</p>}
    </div></section><StockTable stocks={filtered} actions={actions} compare={compare} source={coverage ? `${venue} · ${coverage.venue_end[venue]} · Unadjusted closes` : undefined} label="Matching stocks" />
  </div>
}
