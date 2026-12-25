import { useEffect, useId, useRef, useState } from 'react'
import { ArrowLeft, ArrowRight, ArrowUpRight, ChartCandlestick, Download, Maximize, Network, Plus, Sparkles, Star, X, Zap } from 'lucide-react'
import { Badge, CardHead, card, control, figure, iconButton, primary, secondary } from './dashboard-ui'
import { cap, exchangeMatch, exportCsv, metric, movement, mutedLink, RiskBadge, Select, StockTable, type TableActions } from './MarketDirectory'
import { coverageReference, demoStatements, marketDate, newsArticles, pct, plain, quoteMoney, watchKey, type FinancialPeriod, type HistoricalPrice, type NewsArticle, type StatementRow, type Stock } from './market-service'
import { marketApi, marketMode } from './market-api'
import { company, depends, evidenceRecord, money, riskService, type Holding, type Scenario } from './risk-service'
import { sampleCost } from './portfolio-models'

const detailTabs = ['Overview', 'Financials', 'Technical analysis', 'AI risk', 'Dependencies', 'News', 'Historical data'] as const
const tableWrap = 'max-h-[min(550px,65dvh)] overflow-auto overscroll-contain px-4 pb-4 sm:px-5 [&_thead]:sticky [&_thead]:top-0 [&_thead]:z-10 [&_thead_th:first-child]:sticky [&_thead_th:first-child]:left-0 [&_thead_th:first-child]:bg-depth [&_tbody_th:first-child]:sticky [&_tbody_th:first-child]:left-0 [&_tbody_th:first-child]:bg-surface [&_tbody_th:first-child]:shadow-[5px_0_8px_-5px_#0c243170]'
const missing = (text: string) => <p className="px-5 pb-5 text-sm text-muted">{text}</p>
const pane = 'grid gap-4'
const dateFor = (day: string) => marketDate(new Date(`${day}T12:00:00Z`))
const illustrative = (stock: Stock) => marketMode === 'demo' || Boolean(stock.pilotId)
const closeClass = 'fixed inset-0 m-auto max-h-[90dvh] w-[calc(100%-2rem)] max-w-5xl overflow-auto rounded-xl border border-line bg-surface text-ink shadow-xl backdrop:bg-black/60'
const countRange = [[5,'5D'], [22,'1M'], [64,'3M'], [90,'MAX']] as const
type Resource<T> = { status: 'loading' } | { status: 'ready'; data: T } | { status: 'error'; message: string }
function useStockResource<T>(load: (signal: AbortSignal) => Promise<T>, enabled: boolean, symbol: string, variant = '') {
  const [attempt, setAttempt] = useState(0)
  const key = JSON.stringify([symbol, variant, attempt])
  const [result, setResult] = useState<{ key: string; resource: Resource<T> }>()
  useEffect(() => {
    if (!enabled) return
    const abort = new AbortController()
    load(abort.signal).then(data => {
      if (!abort.signal.aborted) setResult({ key, resource: { status: 'ready', data } })
    }, error => {
      if (!abort.signal.aborted) setResult({ key, resource: { status: 'error', message: error instanceof Error ? error.message : 'Could not load this data.' } })
    })
    return () => abort.abort()
  }, [enabled, key])
  const resource: Resource<T> = result?.key === key ? result.resource : { status: 'loading' }
  return [resource, () => setAttempt(n => n + 1)] as const
}
function ResourceStatus({ resource, retry, loading }: { resource: Resource<unknown>; retry: () => void; loading: string }) {
  if (resource.status === 'ready') return null
  return <div className="px-5 pb-5 text-sm"><p role={resource.status === 'error' ? 'alert' : 'status'} className={resource.status === 'error' ? 'text-risk' : 'text-muted'}>{resource.status === 'error' ? resource.message : loading}</p>{resource.status === 'error' && <button className={`${secondary} mt-2`} onClick={retry}>Retry</button>}</div>
}
function PriceChart({ stock }: { stock: Stock }) {
  const [range, setRange] = useState(stock.history.length)
  const [chart, setChart] = useState('Area')
  const [average, setAverage] = useState(false)
  const [showVolume, setShowVolume] = useState(true)
  const [pointer, setPointer] = useState<number | null>(null)
  const [end, setEnd] = useState(stock.history.length)
  const [expanded, setExpanded] = useState(false)
  const dialog = useRef<HTMLDialogElement>(null)
  const uid = useId()
  const shown = stock.history.slice(Math.max(0, end - range), end)
  const active = Math.min(pointer ?? shown.length - 1, shown.length - 1)
  const width = 720, height = 240, top = 8, bottom = 188
  const low = Math.min(...shown.map(p => p.low)), high = Math.max(...shown.map(p => p.high)), span = Math.max(high - low, 1)
  const axisTop = low + span
  const maxV = Math.max(1, ...shown.map(p => p.volume ?? 0))
  const x = (i: number) => 12 + i / Math.max(1, shown.length - 1) * (width - 24)
  const y = (n: number) => top + (axisTop - n) / span * (bottom - top)
  const points = shown.map((p, i) => `${x(i)},${y(p.close)}`).join(' ')
  const pending = shown[active]
  const ticks = [axisTop, (axisTop + low) / 2, low]
  const mean = shown.map((_, i) => {
    const at = end - shown.length + i
    return at < 19 ? '' : `${x(i)},${y(stock.history.slice(at - 19, at + 1).reduce((sum, p) => sum + p.close, 0) / 20)}`
  }).filter(Boolean).join(' ')
  if (stock.history.length < 2) return <section className={card}><CardHead title="Historical prices" />{missing('Not enough recorded prices to chart this security.')}</section>
  const content = (full: boolean) => <div className="grid gap-4 p-4 sm:p-5">
    <div className="flex flex-wrap items-end justify-between gap-3">
      <div className="flex flex-wrap gap-1" role="group" aria-label="Price chart range">{countRange.filter(([n]) => n < stock.history.length && n !== 90).concat([[90,'MAX']]).map(([n, label]) => {
        const count = label === 'MAX' ? stock.history.length : n
        return <button key={label} className={`min-h-11 min-w-11 rounded-lg border px-2 text-sm font-semibold ${range === count ? 'border-line bg-selected text-primary' : 'border-transparent text-muted hover:bg-depth'}`} aria-pressed={range === count} onClick={() => { setRange(count); setPointer(null); setEnd(stock.history.length) }}>{label}</button>
      })}</div>
      <div className="flex flex-wrap items-end gap-2"><Select label="Chart type" options={['Area', 'Line', 'Candlestick']} value={chart} set={setChart} />{!full && <button className={iconButton} title="Fullscreen price chart" aria-label="Fullscreen price chart" onClick={() => { setExpanded(true); dialog.current?.showModal() }}><Maximize size={17} /></button>}</div>
    </div>
    <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-3 rounded-md border border-line bg-depth px-3 py-3 text-sm" aria-live="off"><div><p className="text-muted">{dateFor(pending.date)} · Close</p><strong className={`${figure} text-xl font-medium`}>{quoteMoney(pending.close)}</strong></div><dl className="grid flex-[1_1_15rem] grid-cols-2 gap-2 sm:flex sm:flex-wrap sm:justify-end sm:gap-x-4">{[['Open', quoteMoney(pending.open)], ['High', quoteMoney(pending.high)], ['Low', quoteMoney(pending.low)], ['Volume', metric(pending.volume)]].map(([label, value]) => <div key={label}><dt className="text-muted">{label}</dt><dd className="font-mono font-medium">{value}</dd></div>)}</dl></div>
    <div className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-2">
      <div aria-hidden="true" className={`grid grid-cols-1 grid-rows-1 text-right font-mono text-xs whitespace-nowrap text-muted ${full ? 'h-80' : 'h-54 sm:h-64'}`}>{ticks.map((v, i) => <span key={i} className="relative col-start-1 row-start-1 self-start -translate-y-1/2" style={{ top: `${y(v) / height * 100}%` }}>₹{plain.format(v)}</span>)}</div>
      <svg viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" role="img" aria-label={`${stock.symbol} ${chart.toLowerCase()} chart; close ${quoteMoney(pending.close)}. Use the observation slider for point values.`} className={`w-full ${full ? 'h-80' : 'h-54 sm:h-64'}`} onPointerMove={e => {
        if (e.pointerType === 'touch') return
        const rect = e.currentTarget.getBoundingClientRect()
        setPointer(Math.max(0, Math.min(shown.length - 1, Math.round((e.clientX - rect.left) / rect.width * (shown.length - 1)))))
      }} onPointerDown={e => {
        if (e.pointerType !== 'touch') return
        const rect = e.currentTarget.getBoundingClientRect()
        setPointer(Math.max(0, Math.min(shown.length - 1, Math.round((e.clientX - rect.left) / rect.width * (shown.length - 1)))))
      }} onPointerLeave={e => { if (e.pointerType !== 'touch') setPointer(null) }}>
        <defs><linearGradient id={`${uid}-${full}-price`} x2="0" y2="1"><stop stopColor="var(--primary)" stopOpacity=".18" /><stop offset="1" stopColor="var(--primary)" stopOpacity=".02" /></linearGradient></defs>
        {ticks.map(v => <line key={v} x2={width} y1={y(v)} y2={y(v)} stroke="var(--chart-grid)" strokeDasharray="3 4" vectorEffect="non-scaling-stroke" />)}
        {showVolume && <line x2={width} y1={height - 44} y2={height - 44} stroke="var(--chart-grid)" vectorEffect="non-scaling-stroke" />}
        {showVolume && shown.map((p, i) => p.volume !== null && <rect key={p.date} x={x(i) - 1.5} y={height - 36 * p.volume / maxV} width={Math.max(2, Math.min(10, width / shown.length * .55))} height={36 * p.volume / maxV} fill={p.close >= p.open ? 'var(--gain)' : 'var(--risk)'} opacity=".55" />)}
        {chart === 'Area' && <polygon points={`${x(0)},${bottom} ${points} ${x(shown.length - 1)},${bottom}`} fill={`url(#${uid}-${full}-price)`} />}
        {chart !== 'Candlestick' ? <polyline points={points} fill="none" stroke="var(--primary)" strokeWidth="2" vectorEffect="non-scaling-stroke" /> : shown.map((p, i) => {
          const color = p.close >= p.open ? 'var(--gain)' : 'var(--risk)', w = Math.min(16, width / shown.length * .56)
          return <g key={p.date}><line x1={x(i)} x2={x(i)} y1={y(p.high)} y2={y(p.low)} stroke={color} vectorEffect="non-scaling-stroke" /><rect x={x(i) - w / 2} width={w} y={Math.min(y(p.open), y(p.close))} height={Math.max(1.5, Math.abs(y(p.open) - y(p.close)))} fill={color} /></g>
        })}
        {average && <polyline points={mean} fill="none" stroke="var(--warn)" strokeWidth="2" strokeDasharray="5 4" vectorEffect="non-scaling-stroke" />}
        <line x1={x(active)} x2={x(active)} y1={top} y2={height} stroke="var(--muted)" strokeDasharray="4 4" vectorEffect="non-scaling-stroke" />
        <line x1={0} x2={width} y1={y(pending.close)} y2={y(pending.close)} stroke="var(--muted)" strokeDasharray="4 4" vectorEffect="non-scaling-stroke" />
      </svg>
      <div className="col-start-2 flex justify-between gap-2 text-xs text-muted"><span>{dateFor(shown[0].date)}</span><span>{dateFor(shown.at(-1)!.date)}</span></div>
    </div>
    <div className="flex flex-wrap items-center gap-x-5 gap-y-1 text-sm">
      <label className="flex min-h-11 items-center gap-2"><input type="checkbox" className="accent-primary" checked={showVolume} disabled={!shown.some(p => p.volume !== null)} onChange={e => setShowVolume(e.target.checked)} /> Volume</label><label className="flex min-h-11 items-center gap-2"><input type="checkbox" className="accent-primary" checked={average} disabled={end < 20} onChange={e => setAverage(e.target.checked)} /> 20-session average</label>
      <label className="flex min-h-11 min-w-32 flex-1 items-center gap-2">Observation<input type="range" className="min-w-0 flex-1 accent-primary" min={0} max={shown.length - 1} value={active} aria-valuetext={`${dateFor(pending.date)} · ${quoteMoney(pending.close)}`} onChange={e => setPointer(+e.target.value)} /></label>
    </div>
    {range < stock.history.length && <label className="flex min-h-11 flex-wrap items-center gap-2 text-sm">Pan date window<input type="range" className="min-w-24 flex-1 accent-primary" min={range} max={stock.history.length} value={end} aria-valuetext={dateFor(shown.at(-1)!.date)} onChange={e => { setEnd(+e.target.value); setPointer(null) }} /></label>}
  </div>
  return <section className={card}><CardHead title="Price history" subtitle={illustrative(stock) ? 'Synthetic OHLC, not historical exchange prices' : 'Recorded observations returned by the connected catalog'} /><div className="border-t border-line">{content(false)}</div>
    <dialog ref={dialog} aria-labelledby={`${uid}-title`} className={closeClass} onClose={() => setExpanded(false)}><div className="flex items-center justify-between border-b border-line p-4"><h2 id={`${uid}-title`} className="text-xl font-semibold">{stock.symbol} price history</h2><button className={iconButton} aria-label="Close fullscreen chart" onClick={() => dialog.current?.close()}><X size={18} /></button></div>{expanded && content(true)}</dialog>
  </section>
}

function FinancialStatements({ stock }: { stock: Stock }) {
  const [period, setPeriod] = useState<FinancialPeriod>('Annual')
  const demo = illustrative(stock)
  const [resource, retry] = useStockResource<StatementRow[]>(signal => marketApi.financials(stock.symbol, period, signal), !demo, stock.symbol, period)
  const rows = demo ? demoStatements(stock, period) : resource.status === 'ready' ? resource.data : []
  return <div className={pane}><section className={card}><CardHead title="Financial statements" subtitle={demo ? 'Synthetic examples in ₹ crore · Not company-reported results' : 'Financial statements supplied by the configured service · ₹ crore'}><Select label="Period" options={['Annual','Quarterly']} value={period} set={value => setPeriod(value as FinancialPeriod)} /></CardHead>
    {!demo && resource.status !== 'ready' ? <ResourceStatus resource={resource} retry={retry} loading="Loading financial statements…" /> : rows.length ? <>
      <div className={tableWrap} role="region" tabIndex={0} aria-label="Scrollable financial statements"><table className="w-full text-right text-sm whitespace-nowrap"><thead className="bg-depth text-muted"><tr>{['Period ended', 'Revenue', 'Operating profit', 'Net income', 'Net margin'].map(label => <th key={label} scope="col" className="p-3 first:text-left">{label}</th>)}</tr></thead><tbody className="divide-y divide-line">{[...rows].reverse().map(row => <tr key={row.date}><th scope="row" className="p-3 text-left font-medium">{dateFor(row.date)}</th><td className="p-3 font-mono">{metric(row.revenueCr)}</td><td className="p-3 font-mono">{metric(row.operatingProfitCr)}</td><td className="p-3 font-mono">{metric(row.netIncomeCr)}</td><td className="p-3 font-mono">{row.revenueCr && row.netIncomeCr !== null ? `${plain.format(100 * row.netIncomeCr / row.revenueCr)}%` : '—'}</td></tr>)}</tbody></table></div>
      <div className="px-5 pb-5"><button className={secondary} onClick={() => exportCsv(`${stock.symbol}-${demo ? 'illustrative-' : ''}${period.toLowerCase()}-financials`, [['Source','Period ended','Revenue (₹ crore)','Operating profit (₹ crore)','Net income (₹ crore)'], ...rows.map(r => [demo ? 'Illustrative' : 'Connected service', r.date, r.revenueCr, r.operatingProfitCr, r.netIncomeCr])])}><Download size={16} /> Export financials</button></div>
    </> : missing('No statements are available for this security and period.')}</section>
    <section className={card}><CardHead title="Fundamental indicators" subtitle={demo ? 'Illustrative catalog ratios' : 'Catalog ratios, independent of statement period'} /><dl className="grid grid-cols-2 gap-3 px-5 pb-5 text-sm xl:grid-cols-4">{[['Revenue growth', metric(stock.revenueGrowth,pct)],['Profit growth',metric(stock.profitGrowth,pct)],['Debt to equity',metric(stock.debt)],['P/E',metric(stock.pe)]].map(([label,value]) => <div className="rounded-lg bg-depth p-3" key={label}><dt className="text-muted">{label}</dt><dd className="font-semibold">{value}</dd></div>)}</dl></section>
  </div>
}

export function StockDetails({ stock: record, stocks, actions, back, compare, network, predict, news, openNews }: { stock: Stock | undefined; stocks: Stock[]; actions: TableActions; back: () => void; compare: (id: string) => void; network: (id: string) => void; predict: (id: string) => void; news: () => void; openNews: (id: string) => void }) {
  const [tab, setTab] = useState<typeof detailTabs[number]>('Overview')
  const [historyLimit, setHistoryLimit] = useState(30)
  const requestedHistory = !!record && !illustrative(record) && !record.history.length
  const [history, retryHistory] = useStockResource<HistoricalPrice[]>(signal => marketApi.history(record!.symbol, signal), requestedHistory, record?.symbol ?? '')
  const stock = record && requestedHistory && history.status === 'ready' ? { ...record, history: history.data } : record
  if (!stock) return <section className={card}><CardHead title="Security unavailable" subtitle="This security is not in the current catalog. Return to the list and try another."><button className={secondary} onClick={back}>Back to list</button></CardHead></section>
  const pilotId = stock.pilotId
  const previous = stock.history.at(-2), last = stock.history.at(-1)
  const id = watchKey(stock), watch = actions.watch.includes(id)
  const peers = stocks.filter(s => s.id !== stock.id && s.sector === stock.sector).slice(0, 5)
  const links = pilotId ? riskService.links.filter(l => l.from === pilotId || l.to === pilotId) : []
  const items = [
    ['Previous close', previous ? quoteMoney(previous.close) : '—'], ['Open', last ? quoteMoney(last.open) : '—'],
    ['Day high', last ? quoteMoney(last.high) : '—'], ['Day low', last ? quoteMoney(last.low) : '—'],
    ['Market capitalization', cap(stock.capCr)], ['Trading volume', metric(stock.volume)], ['P/E ratio', metric(stock.pe)], ['P/B ratio', metric(stock.pb)],
    ['Return on equity', metric(stock.roe, pct)], ['Dividend yield', metric(stock.yield, pct)], ['Debt / equity', metric(stock.debt)], ['Annualised volatility', metric(stock.volatility, pct)],
  ]
  return <div className={pane}>
    <section className={card}><div className="flex flex-wrap items-start justify-between gap-4 p-4 sm:p-5">
      <div className="flex min-w-0 items-start gap-3"><span className="grid size-11 shrink-0 place-items-center rounded-xl bg-selected text-sm font-semibold text-primary">{stock.symbol.slice(0,2)}</span><div><div className="flex flex-wrap items-center gap-2"><strong>{stock.symbol}</strong>{stock.exchanges.map(e => <Badge key={e}>{e}</Badge>)}<Badge tone={stock.status === 'Active' ? 'blue' : 'amber'}>{stock.status}</Badge></div><p className="mt-1 text-sm text-muted">{stock.sector} · {stock.industry}</p><p className="mt-1 text-sm text-muted">{[stock.isin && `ISIN ${stock.isin}`, stock.bseCode && `BSE ${stock.bseCode}`].filter(Boolean).join(' · ') || 'Fictional pilot listing'}</p></div></div>
      <div className="min-w-0 sm:text-right"><p className={`${figure} text-3xl font-medium wrap-anywhere`}>{metric(stock.price, quoteMoney)}</p><p className={`mt-1 text-sm font-semibold ${movement(stock.move)}`}>{metric(stock.move, pct)} {stock.move === null ? 'Change unavailable' : 'session change'}</p><p className="mt-1 text-sm text-muted">{last ? `${illustrative(stock) ? 'Illustrative close' : 'Last recorded close'} · ${dateFor(last.date)} IST` : 'Price date unavailable'}</p></div>
    </div><div className="flex flex-wrap gap-2 border-t border-line px-4 py-3 sm:px-5">
      <button className={secondary} onClick={back}><ArrowLeft size={16} /> Explorer</button><button className={secondary} aria-pressed={watch} onClick={() => actions.toggleWatch(id)}><Star size={16} fill={watch ? 'currentColor' : 'none'} />{watch ? 'Watching' : 'Watch'}</button><button className={secondary} disabled={!pilotId} onClick={() => pilotId && actions.add(pilotId)}><Plus size={16} /> Add to portfolio</button><button className={secondary} onClick={() => compare(stock.id)}>Compare in Explorer</button><button className={primary} disabled={!pilotId} onClick={() => pilotId && predict(pilotId)}><Sparkles size={16} /> Analyze risk</button>
      {!pilotId && <p className="w-full text-sm text-muted">Portfolio and prediction actions require fictional pilot data. This security can still be tracked and compared.</p>}
    </div></section>
    <nav aria-label="Stock research sections" className="flex flex-wrap gap-x-3 border-b border-line px-1">{detailTabs.map(section => <button key={section} className={`min-h-11 border-b-2 px-2 text-sm font-semibold ${tab === section ? 'border-primary text-primary' : 'border-transparent text-muted hover:text-ink'}`} aria-pressed={tab === section} onClick={() => setTab(section)}>{section}</button>)}</nav>
    {(tab === 'Overview' || tab === 'Technical analysis' || tab === 'Historical data') && requestedHistory && history.status !== 'ready' ? <section className={card}><CardHead title="Price history" /><ResourceStatus resource={history} retry={retryHistory} loading="Loading price history…" /></section> : (tab === 'Overview' || tab === 'Technical analysis') && <PriceChart key={`${stock.id}:${stock.history.length}`} stock={stock} />}
    {tab === 'Overview' && <>
      <section className={card}><CardHead title="Key statistics" subtitle={marketMode === 'demo' ? 'Illustrative values · Not for investment decisions' : 'Metrics supplied by the connected catalog'} /><dl className="grid grid-cols-2 gap-2 px-4 pb-5 sm:grid-cols-3 sm:px-5 xl:grid-cols-4">{items.map(([key, value]) => <div key={key} className="min-w-0 rounded-lg bg-depth p-3 text-sm"><dt className="text-muted">{key}</dt><dd className="mt-1 font-semibold wrap-anywhere">{value}</dd></div>)}</dl></section>
      <section className={card}><CardHead title="Sector peers" subtitle={`${stock.sector} · Based on directory classification`} />{peers.length ? <ul className="divide-y divide-line px-5 pb-4">{peers.map(peer => <li key={peer.id}><button className="flex min-h-11 w-full items-center justify-between gap-2 text-left text-sm hover:text-primary" onClick={() => actions.open(peer)}><span>{peer.name} · {peer.symbol}</span><span>{metric(peer.price, quoteMoney)}</span></button></li>)}</ul> : missing('No other securities match this sector in the current catalog.')}</section>
    </>}
    {tab === 'Financials' && <FinancialStatements stock={stock} />}
    {tab === 'Technical analysis' && <section className={card}><CardHead title="Price and volatility" subtitle="Use the chart’s 20-session moving average and volume overlays." /><p className="px-5 pb-5 text-sm text-muted">Annualised volatility: <strong className="text-ink">{metric(stock.volatility,pct)}</strong>. Volatility describes the size of price swings, not their direction.</p></section>}
    {tab === 'AI risk' && <section className={card}><CardHead title="Risk coverage" subtitle={pilotId ? 'Experimental pilot only. This indicator is not a validated probability.' : 'No supported prediction for this security.'}><RiskBadge value={stock.risk} /></CardHead>{pilotId ? <div className="px-5 pb-5"><button className={primary} onClick={() => predict(pilotId)}>Open AI Risk Predictor <ArrowRight size={16} /></button></div> : missing('Risk is unavailable until a valid result is provided by the model service.')}</section>}
    {tab === 'Dependencies' && <section className={card}><CardHead title="Documented and hypothetical links" subtitle="Synthetic evidence is clearly flagged."><button className={secondary} disabled={!pilotId} onClick={() => pilotId && network(pilotId)}><Network size={16} /> Explore network</button></CardHead>{links.length ? <ul className="divide-y divide-line px-5 pb-4 text-sm">{links.map(link => <li className="py-3" key={link.id}><div className="flex flex-wrap items-center gap-2"><strong>{depends(link)}</strong><Badge tone={link.verified ? 'blue' : 'amber'}>{link.verified ? 'Verified in demo' : 'Unverified'}</Badge></div><p className="mt-1 text-muted">{evidenceRecord(link).source} · {evidenceRecord(link).year}</p></li>)}</ul> : missing('No verified dependency dataset is available for this security.')}</section>}
    {tab === 'News' && <section className={card}><CardHead title="Related news"><button className={secondary} onClick={news}>Open Market News <ArrowUpRight size={16} /></button></CardHead>{newsArticles.some(a => a.companyId === pilotId) ? <ul className="space-y-3 px-5 pb-5">{newsArticles.filter(a => a.companyId === pilotId).map(a => <li key={a.id} className="rounded-lg bg-depth p-3 text-sm"><button className={mutedLink} onClick={() => openNews(a.id)}>{a.headline}<ArrowRight size={16}/></button><p className="mt-1 text-muted">{a.summary}</p></li>)}</ul> : missing('No related articles are available in the current sample.')}</section>}
    {tab === 'Historical data' && (!requestedHistory || history.status === 'ready') && <section className={card}><CardHead title="Historical observations" subtitle={`${illustrative(stock) ? 'Synthetic OHLC series' : 'Connected price history'} · Showing ${Math.min(historyLimit, stock.history.length)} of ${stock.history.length}`}><button className={secondary} disabled={!stock.history.length} onClick={() => exportCsv(`${stock.symbol}-${illustrative(stock) ? 'illustrative-' : ''}prices`, [['Source','Date','Open','High','Low','Close','Volume'], ...stock.history.map(p => [illustrative(stock) ? 'Illustrative' : 'Connected service',p.date,p.open,p.high,p.low,p.close,p.volume])])}><Download size={16} /> Export history</button></CardHead>{stock.history.length ? <><div className={tableWrap} role="region" tabIndex={0} aria-label="Scrollable historical prices"><table className="w-full text-right text-sm whitespace-nowrap"><thead className="bg-depth text-muted"><tr>{['Date','Open','High','Low','Close','Volume'].map(x => <th scope="col" className="p-2 first:text-left" key={x}>{x}</th>)}</tr></thead><tbody className="divide-y divide-line">{stock.history.slice(-historyLimit).reverse().map(p => <tr key={p.date}><th scope="row" className="p-2 text-left font-medium">{dateFor(p.date)}</th>{[p.open,p.high,p.low,p.close].map((n,i) => <td className="p-2 font-mono" key={i}>{quoteMoney(n)}</td>)}<td className="p-2">{metric(p.volume)}</td></tr>)}</tbody></table></div>{historyLimit < stock.history.length && <div className="px-5 pb-5"><button className={secondary} onClick={() => setHistoryLimit(n => n + 30)}>Show 30 older sessions</button></div>}</> : missing('No historical observations to display.')}</section>}
  </div>
}

export function SectorHeatmap({ stocks, actions, holdings, compare }: { stocks: Stock[]; actions: TableActions; holdings: Holding[]; compare: string[] }) {
  const [exchange, setExchange] = useState('All exchanges'), [sector, setSector] = useState('All sectors')
  const [size, setSize] = useState('Market capitalization'), [color, setColor] = useState('Daily performance')
  const [layout, setLayout] = useState<'map' | 'table'>('map')
  const [tileFocus, setTileFocus] = useState('')
  const dialog = useRef<HTMLDialogElement>(null)
  const available = stocks.filter(s => exchangeMatch(s, exchange) && (sector === 'All sectors' || s.sector === sector))
  const weight = (s: Stock) => size === 'Market capitalization' ? s.capCr ?? 0 : size === 'Trading volume' ? s.volume ?? 0 : holdings.find(h => h.id === s.pilotId)?.shares! * (s.price ?? 0) || 0
  const colorMetric = (s: Stock) => {
    if (color === 'Risk score') return s.risk === null ? null : -s.risk / 2000
    if (color === 'Volatility') return s.volatility === null ? null : -s.volatility / 10
    if (color === 'Daily performance') return s.move
    const n = color === 'Weekly performance' ? 6 : 23
    return s.price !== null && s.history.length >= n ? s.price / s.history.at(-n)!.close - 1 : null
  }
  const label = (s: Stock) => { const value = colorMetric(s); return value === null ? 'Unavailable' : color === 'Risk score' ? `${s.risk}/100` : color === 'Volatility' ? `${((s.volatility ?? 0) * 100).toFixed(1)}%` : pct(value) }
  const tiles = available.filter(s => weight(s) > 0)
  const groups = [...new Set(tiles.map(s => s.sector))].map(label => ({ label, rows: tiles.filter(s => s.sector === label).sort((a,b) => weight(b) - weight(a)) })).sort((a,b) => b.rows.reduce((sum,s) => sum + weight(s),0) - a.rows.reduce((sum,s) => sum + weight(s),0))
  const grid = (full = false) => groups.length ? <div className={`grid grid-cols-1 gap-3 p-4 sm:grid-cols-2 sm:p-5 ${full ? 'lg:grid-cols-3' : 'xl:grid-cols-3'}`}>
    {groups.map(group => <section key={group.label} className="min-w-0 rounded-lg bg-depth p-2"><h3 className="px-1 pb-2 text-sm font-semibold">{group.label}</h3><div className="flex min-h-[82px] flex-wrap gap-1.5">{group.rows.map(s => {
      const amount = colorMetric(s), intensity = amount === null || amount === 0 ? 0 : Math.max(7, Math.min(25, Math.abs(amount) * 700))
      const fill = amount === null ? 'var(--line)' : `color-mix(in srgb, ${amount < 0 ? 'var(--risk)' : 'var(--gain)'} ${tileFocus && tileFocus !== s.id ? Math.min(5, intensity) : intensity}%, var(--surface))`
      return <button key={s.id} onFocus={() => setTileFocus(s.id)} onBlur={() => setTileFocus('')} onPointerEnter={e => { if (e.pointerType === 'mouse') setTileFocus(s.id) }} onPointerLeave={e => { if (!e.currentTarget.matches(':focus-visible')) setTileFocus('') }} onClick={() => { setTileFocus(''); if (full) dialog.current?.close(); actions.open(s) }} className="min-h-16 min-w-[100px] rounded-md border border-line px-2 py-2 text-left text-sm transition-[transform,box-shadow,background-color] duration-200 motion-safe:hover:-translate-y-0.5 hover:border-primary hover:shadow-md" style={{ flexGrow: Math.max(1, weight(s) / weight(group.rows[0]) * 6), flexBasis: '100px', background: fill }} aria-label={`${s.name}, ${label(s)}, open stock research`} title={`${s.name} · ${metric(s.price,quoteMoney)} · ${s.sector} · ${cap(s.capCr)} · ${label(s)}`}><strong className="block wrap-anywhere">{s.symbol}</strong><span className="font-mono">{label(s)}</span></button>
    })}</div></section>)}
  </div> : <p className="p-5 text-sm text-muted" role="status">No stocks have the sizing data for these filters. Try another exchange, sector, or size metric.</p>
  return <div className={pane}>
    <section className={`${card} grid gap-3 p-4 sm:grid-cols-2 xl:grid-cols-4`}><Select label="Exchange" value={exchange} set={setExchange} options={['All exchanges','NSE','BSE','Dual listed']} /><Select label="Sector" value={sector} set={setSector} options={['All sectors', ...new Set(stocks.map(s => s.sector))]} /><Select label="Tile size" value={size} set={setSize} options={['Market capitalization','Trading volume','Portfolio allocation']} /><Select label="Tile color" value={color} set={setColor} options={['Daily performance','Weekly performance','Monthly performance','Risk score','Volatility']} /></section>
    <section className={card}><CardHead title="Sector heatmap" subtitle={`${tiles.length} visible securities · ${available.length - tiles.length} without sizing data`}><div className="flex flex-wrap gap-2"><button className={secondary} aria-pressed={layout === 'map'} onClick={() => setLayout('map')}>Heatmap</button><button className={secondary} aria-pressed={layout === 'table'} onClick={() => setLayout('table')}>Data table</button><button className={iconButton} aria-label="Fullscreen heatmap" onClick={() => dialog.current?.showModal()}><Maximize size={16} /></button></div></CardHead>
      <p className="flex flex-wrap gap-x-4 gap-y-2 border-t border-line px-5 py-3 text-sm"><span className="font-semibold">{color}</span>{['Risk score','Volatility'].includes(color) ? <span className="text-risk">Stronger red: higher values</span> : <><span className="text-gain">Green: positive</span><span className="text-risk">Red: negative</span></>}<span className="text-muted">Grey: unavailable</span></p>
      {layout === 'map' && grid()}
    </section>
    {layout === 'table' && <><section className={card}><CardHead title={`Accessible values · ${color}`} /><ul className="grid gap-2 px-5 pb-5 sm:grid-cols-3">{tiles.map(s => <li key={s.id} className="flex justify-between gap-2 rounded-lg bg-depth px-3 text-sm"><button className={mutedLink} onClick={() => actions.open(s)}>{s.symbol}</button><span className="self-center">{label(s)}</span></li>)}</ul></section><StockTable stocks={tiles} actions={actions} compare={compare} label="Heatmap securities" /></>}
    <dialog className={closeClass} ref={dialog} aria-labelledby="full-heatmap"><div className="flex items-center justify-between p-4"><h2 id="full-heatmap" className="text-xl font-semibold">Sector heatmap · {color}</h2><button className={iconButton} aria-label="Close fullscreen heatmap" onClick={() => dialog.current?.close()}><X size={17} /></button></div>{grid(true)}</dialog>
  </div>
}

export function MarketNews({ holdings, watch, updated, openStock, simulate, articleId, openArticle, closeArticle }: { holdings: Holding[]; watch: string[]; updated: Date; openStock: (id: string) => void; simulate: (id: string, type: Scenario['type']) => void; articleId: string; openArticle: (id: string) => void; closeArticle: () => void }) {
  const [scope, setScope] = useState('All news'), [sentiment, setSentiment] = useState('All sentiments'), [impact, setImpact] = useState('Any impact')
  const dialog = useRef<HTMLDialogElement>(null)
  const active = newsArticles.find(article => article.id === articleId)
  useEffect(() => {
    if (active && !dialog.current?.open) dialog.current?.showModal()
    if (!active && dialog.current?.open) dialog.current.close()
  }, [active])
  const shown = newsArticles.filter(a => (scope === 'All news' || (scope === 'My portfolio' ? holdings.some(h => h.id === a.companyId) : watch.includes(a.companyId))) && (sentiment === 'All sentiments' || a.sentiment === sentiment) && (impact === 'Any impact' || a.impact === impact))
  const published = (article: NewsArticle) => `${marketDate(new Date(+updated - article.hoursAgo * 3600000))} · ${new Intl.DateTimeFormat('en-IN', { hour: 'numeric', minute: '2-digit', timeZone: 'Asia/Kolkata' }).format(new Date(+updated - article.hoursAgo * 3600000))} IST`
  const connected = active ? riskService.links.filter(l => l.from === active.companyId || l.to === active.companyId) : []
  return <div className={pane}><section className={`${card} grid gap-3 p-4 sm:grid-cols-3`}><Select label="News coverage" value={scope} set={setScope} options={['All news','My portfolio','My watchlist']} /><Select label="Sentiment" value={sentiment} set={setSentiment} options={['All sentiments','Positive','Negative','Neutral']} /><Select label="Potential impact" value={impact} set={setImpact} options={['Any impact','High','Moderate','Low']} /></section>
    {articleId && !active && <div className={`${card} flex flex-wrap items-center gap-3 p-4 text-sm`}><p role="status">This event is not in the demo news catalog.</p><button className={secondary} onClick={closeArticle}>Browse all events</button></div>}
    {!shown.length ? <div className={`${card} p-5 text-sm text-muted`}><p role="status">No articles match these filters.</p><button className={`${secondary} mt-2`} onClick={() => { setScope('All news'); setSentiment('All sentiments'); setImpact('Any impact') }}>Reset news filters</button></div> : <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{shown.map(a => <article className={`${card} flex flex-col p-5`} key={a.id}><p className="text-sm font-semibold text-primary">{a.publisher}</p><h2 className="mt-2 text-lg leading-snug font-semibold">{a.headline}</h2><p className="mt-2 text-sm text-muted">{published(a)}</p><div className="mt-3 flex flex-wrap gap-2"><Badge>{a.companyId} · {company(a.companyId).sector}</Badge><Badge tone={a.sentiment === 'Negative' ? 'red' : 'blue'}>{a.sentiment} sentiment</Badge><Badge tone={a.impact === 'High' ? 'amber' : 'blue'}>{a.impact} impact</Badge></div><p className="mt-3 mb-2 flex-1 text-sm leading-relaxed text-muted">{a.summary}</p><a href={`#news/${encodeURIComponent(a.id)}`} className={mutedLink} onClick={e => { if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return; e.preventDefault(); openArticle(a.id) }}>Read event analysis <ArrowRight size={16} /></a></article>)}</div>}
    <p className="text-sm text-muted">All articles are fictional. Sentiment is not a forecast of stock performance.</p>
    <dialog className="fixed inset-y-0 right-0 left-auto m-0 h-dvh max-h-none w-full max-w-lg overflow-auto border-l border-line bg-surface text-ink backdrop:bg-black/55" ref={dialog} aria-labelledby="event-title" onClose={closeArticle}><div className="grid gap-4 p-5"><div className="flex items-start justify-between gap-3"><div><Badge>Fictional event analysis</Badge><h2 className="mt-2 text-xl font-semibold" id="event-title">{active?.headline ?? 'Event analysis'}</h2></div><button className={iconButton} autoFocus aria-label="Close event analysis" onClick={() => dialog.current?.close()}><X size={18} /></button></div>{active && <>
      <p className="text-sm text-muted">{active.summary}</p><p className="text-sm text-muted">Source: {active.publisher} · {published(active)}. No external article exists for this fictional event.</p>
      <button className={secondary} onClick={() => { dialog.current?.close(); openStock(active.companyId) }}>Open {active.companyId} <ArrowUpRight size={16} /></button>
      <div className="rounded-lg bg-depth p-4 text-sm"><h3 className="font-semibold">Potential network exposure</h3><ul className="mt-2 list-disc space-y-2 pl-5 text-muted">{connected.map(l => <li key={l.id}>{depends(l)} · {l.verified ? 'verified in demo' : 'unverified'}</li>)}</ul><p className="mt-3 text-muted">{holdings.filter(h => h.id === active.companyId || connected.some(l => l.from === h.id || l.to === h.id)).length} holdings are directly named or connected. This does not estimate a loss.</p></div>
      <button className={primary} onClick={() => { dialog.current?.close(); simulate(active.companyId, active.scenario) }}><Zap size={16} /> Configure related simulation</button>
    </>}</div></dialog>
  </div>
}

export function CoverageView({ stocks, inspect }: { stocks: Stock[]; inspect: (stock: Stock) => void }) {
  const c = coverageReference
  const present = stocks.filter(s => s.history.length > 0)
  const rows = [['Directory records', stocks.length], ['Active entries', stocks.filter(s => s.status === 'Active').length], ['NSE entries', stocks.filter(s => s.exchanges.includes('NSE')).length], ['BSE entries', stocks.filter(s => s.exchanges.includes('BSE')).length], ['Dual listed', stocks.filter(s => s.exchanges.length > 1).length], ['Price history', present.length]] as const
  return <div className={pane}><section className={card}><CardHead title="Coverage of the loaded catalog" subtitle={marketMode === 'demo' ? 'Illustrative catalog · No live feed' : 'Connected catalog · No live exchange claim'}><Badge>{marketMode === 'demo' ? 'Hypothetical' : 'Connected'}</Badge></CardHead><dl className="grid grid-cols-2 gap-2 px-5 pb-5 lg:grid-cols-3">{rows.map(([label,count]) => <div key={label} className="rounded-lg bg-depth p-3"><dt className="text-sm text-muted">{label}</dt><dd className="text-xl font-semibold">{plain.format(count)}</dd></div>)}</dl></section>
    <section className={card}><CardHead title="Project reference snapshot" subtitle={`${c.period} historical study · Project-reported figures, not loaded into the preview`}><Badge tone="amber">Historical reference</Badge></CardHead>
      <div className="grid gap-3 px-5 pb-5 sm:grid-cols-2">{[['Active equity records',c.active,c.directory],['Active equity with recent data',c.recent,c.active],['Active equity with seven-year history',c.complete,c.active],['Provisional classifications',c.provisional,c.active]].map(([name,n,total]) => <div key={name} className="rounded-lg bg-depth p-3 text-sm"><p className="font-semibold">{name}</p><p className="mt-1 text-muted">{plain.format(+n)} of {plain.format(+total)}</p><progress className="mt-2 w-full accent-primary" aria-label={String(name)} value={Number(n)} max={Number(total)} /></div>)}</div>
      <p className="border-t border-line px-5 py-3 text-sm text-muted"><strong className="text-ink">{plain.format(c.directory)}</strong> project directory records · <strong className="text-ink">{c.dates}</strong> recent exchange dates in the project snapshot</p>
    </section>
    <section className={card}><CardHead title="No price history in the catalog" subtitle={`${stocks.length - present.length} records without embedded history · Up to 15 shown. Unavailable values are not treated as zero.`} /><ul className="divide-y divide-line px-5 pb-5 text-sm">{stocks.filter(s => !s.history.length).slice(0,15).map(s => <li key={s.id} className="flex flex-wrap items-center justify-between gap-2 py-1"><button className={mutedLink} onClick={() => inspect(s)}>{s.name} · {s.symbol}<ArrowUpRight size={15} /></button><Badge tone="amber">Not in catalog</Badge></li>)}</ul>{present.length === stocks.length && missing('No missing history in the currently loaded records.')}</section>
  </div>
}
