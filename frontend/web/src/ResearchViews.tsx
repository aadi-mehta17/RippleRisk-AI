import { useMemo, useState, type Dispatch, type ReactNode, type SetStateAction } from 'react'
import { Activity, ArrowDownRight, ArrowUpRight, Bell, BriefcaseBusiness, ChartNoAxesCombined, ChevronDown, GitFork, Plus, ShieldAlert, Sparkles, X } from 'lucide-react'
import RiskChart from './RiskChart'
import { Badge, CardHead, Metric, card, control, figure, iconButton, primary, secondary } from './dashboard-ui'
import { company, holdingValue, money, percent, riskService, scenarioResults, type Holding, type Scenario } from './risk-service'
import { defaultPathConfig, forecast, forecastScenarios, sampleCost, simulatePaths, volatility, type ForecastScenario } from './portfolio-models'
import { marketDate, newsArticles, sharedCloses, thresholdMet, watchKey, type Stock } from './market-service'
import type { Watchlist } from './contracts'
import { initialWatchlistEditor, samplePredictionId } from './demo-workspace'

const metrics = 'grid gap-3 sm:grid-cols-2 xl:grid-cols-4'
const split = 'grid items-start gap-5 xl:grid-cols-[minmax(0,1.65fr)_minmax(0,1fr)]'
const tone = (n: number) => n < 0 ? 'text-risk' : n > 0 ? 'text-gain' : 'text-muted'
const signed = (n: number) => `${n > 0 ? '+' : ''}${percent(n)}`
const compact = (n: number) => new Intl.NumberFormat('en-IN', { notation: 'compact', maximumFractionDigits: 1, style: 'currency', currency: 'INR' }).format(n)

function Field({ label, children }: { label: string; children: ReactNode }) {
  return <label className="grid min-w-0 gap-1 text-sm font-medium">{label}{children}</label>
}
function Options({ ids = riskService.companies.map(c => c.id) }: { ids?: string[] }) {
  return <>{ids.map(id => <option value={id} key={id}>{company(id).name} ({id})</option>)}</>
}
function Method({ title, children }: { title: string; children: ReactNode }) {
  return <details className={`${card} group px-5`}><summary className="flex min-h-12 list-none items-center justify-between gap-2 text-sm font-semibold">{title}<ChevronDown size={16} className="shrink-0 text-primary group-open:rotate-180" /></summary><div className="max-w-prose border-t border-line pt-3 pb-4 text-sm leading-relaxed text-muted">{children}</div></details>
}
type Series = { label: string; values: number[]; color: string; faint?: boolean; dashed?: boolean }
function Lines({ series, labels, format, description, bands = [] }: { series: Series[]; labels: string[]; format: (n: number) => string; description: string; bands?: { lower: number[]; upper: number[]; opacity: number }[] }) {
  const [observation, setObservation] = useState<number>()
  const values = [...series.flatMap(s => s.values), ...bands.flatMap(b => [...b.lower, ...b.upper])]
  const low = Math.min(...values), high = Math.max(...values)
  const delta = high - low || Math.max(Math.abs(high) * .1, .01)
  const min = low - delta * .08, max = high + delta * .08
  const count = series[0].values.length
  const selected = Math.max(0, Math.min(observation ?? count - 1, count - 1))
  const reading = `Point ${selected + 1} of ${count}: ${series.filter(s => !s.faint).map(s => `${s.label} ${format(s.values[selected])}`).join(' · ')}`
  const x = (i: number) => i / Math.max(1, count - 1) * 600
  const y = (n: number) => (max - n) / (max - min) * 176 + 4
  return <div className="min-w-0 px-4 pb-4 sm:px-5">
    <div className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-2 sm:gap-x-3">
      <div className="flex h-46 flex-col justify-between py-0.5 text-right font-mono text-xs text-muted sm:h-56">{[max, (max + min) / 2, min].map((n, i) => <span key={i}>{format(n)}</span>)}</div>
      <svg viewBox="0 0 600 184" preserveAspectRatio="none" role="img" aria-label={description} className="h-46 w-full overflow-visible sm:h-56">
        {[4, 92, 180].map(n => <line key={n} x2="600" y1={n} y2={n} stroke="var(--chart-grid)" strokeDasharray="4 4" vectorEffect="non-scaling-stroke" />)}
        {bands.map(b => <polygon key={b.opacity} fill="var(--primary)" fillOpacity={b.opacity} points={[...b.upper.map((n,i) => `${x(i)},${y(n)}`), ...b.lower.map((n,i) => `${x(i)},${y(n)}`).reverse()].join(' ')} />)}
        {series.map(s => <polyline key={s.label} points={s.values.map((n, i) => `${x(i)},${y(n)}`).join(' ')} stroke={s.color} strokeWidth={s.faint ? 1 : 2.5} strokeOpacity={s.faint ? .42 : 1} strokeDasharray={s.dashed ? '5 4' : undefined} strokeLinecap="round" strokeLinejoin="round" fill="none" vectorEffect="non-scaling-stroke" />)}
        <line x1={x(selected)} x2={x(selected)} y2="184" stroke="var(--muted)" strokeDasharray="4 4" vectorEffect="non-scaling-stroke" />
      </svg>
      <div className="@container col-start-2 mt-1 flex justify-between gap-1 text-xs text-muted">{labels.map((label, i) => <span className={i > 0 && i < labels.length - 1 ? 'hidden @min-[210px]:block' : undefined} key={i}>{label}</span>)}</div>
    </div>
    <label className="mt-3 grid min-h-11 gap-1 text-sm text-muted">Inspect chart values
      <input type="range" min={0} max={Math.max(0, count - 1)} value={selected} aria-valuetext={reading} onChange={e => setObservation(+e.target.value)} className="w-full min-w-0 accent-primary" />
      <output className="wrap-anywhere">{reading}</output>
    </label>
  </div>
}
function Sparkline({ values, label }: { values: number[]; label: string }) {
  const min = Math.min(...values), spread = Math.max(...values) - min || 1
  return <svg role="img" aria-label={label} viewBox="0 0 102 32" className={`h-8 w-[102px] ${tone(values.at(-1)! - values[0])}`}><polyline points={values.map((n, i) => `${1 + 100 * i / (values.length - 1)},${30 - 28 * (n - min) / spread}`).join(' ')} fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" /></svg>
}

export function ForecastView({ defaultId = samplePredictionId }: { defaultId?: string }) {
  const [id, setId] = useState(defaultId)
  const [horizon, setHorizon] = useState(90)
  const [scenario, setScenario] = useState<ForecastScenario>('Baseline')
  const [showExample, setShowExample] = useState(false)
  const model = useMemo(() => forecast(id, horizon, scenario), [id, horizon, scenario])
  const score = Math.round(model.probability * 100)
  const level = score >= 60 ? 'Elevated' : score >= 35 ? 'Moderate' : 'Lower'
  const strongest = [...model.factors].sort((a, b) => b.weight - a.weight)[0]
  return <div className="grid gap-5">
    <section className={`${card} border-l-2 border-l-primary`}><CardHead title="Verified predictions unavailable" subtitle="No trained model is connected. Explore an optional heuristic example using fictional listings; its scores are not calibrated probabilities."><Badge><Sparkles size={14} /> Illustrative only</Badge></CardHead>
      <div className="px-5 pb-5"><button className={showExample ? secondary : primary} aria-expanded={showExample} onClick={() => setShowExample(v => !v)}>{showExample ? 'Hide illustrative example' : 'Show illustrative example'}<ChevronDown size={16} className={showExample ? 'rotate-180' : ''} /></button></div>
    </section>
    {showExample && <><section className={card}><CardHead title="Example settings" subtitle="Compare a fictional company against an equally weighted benchmark of nine fictional listings." />
      <div className="grid gap-3 px-5 pb-5 sm:grid-cols-3">
        <Field label="Company"><select className={control} value={id} onChange={e => setId(e.target.value)}><Options /></select></Field>
        <Field label="Forecast horizon"><select className={control} value={horizon} onChange={e => setHorizon(+e.target.value)}>{[30, 90, 180, 365].map(n => <option key={n} value={n}>{n} days</option>)}</select></Field>
        <Field label="Market scenario"><select className={control} value={scenario} onChange={e => setScenario(e.target.value as ForecastScenario)}>{Object.keys(forecastScenarios).map(s => <option key={s}>{s}</option>)}</select></Field>
      </div>
    </section>
    <div className="grid gap-3 sm:grid-cols-3" aria-live="polite">
      <Metric label="Illustrative risk score" value={`${score} / 100`} detail={`${level} example score · ${company(id).name}`} icon={ShieldAlert} warning={score >= 60} />
      <Metric label="Selected horizon" value={`${horizon} days`} detail="Relative to the fictional benchmark" icon={ArrowDownRight} />
      <Metric label="Validation" value="Unavailable" detail={model.linkCount ? `${percent(model.coverage)} of incoming links marked verified in demo data only` : 'No incoming links in the demo data'} icon={Activity} />
    </div>
    <div className={split}>
      <section className={card}><CardHead title="Underperformance risk trend" subtitle="Six weekly snapshots under your selected scenario and horizon." />
        <Lines series={[{ label: 'Illustrative score', color: 'var(--primary)', values: model.trend.map(p => p.probability * 100) }]} labels={[model.trend[0].date, model.trend[2].date, model.trend[5].date]} format={n => `${Math.round(n)}/100`} description={model.trend.map(p => `${p.date}: ${Math.round(p.probability * 100)}/100`).join(', ')} />
        <div className="border-t border-line px-5 py-4 text-sm"><h3 className="font-semibold">What drives this example?</h3><p className="mt-1 text-muted">{strongest.title} contributes most to {company(id).name}’s example score under {scenario.toLowerCase()} conditions. This score does not measure the chance of trailing a benchmark or losing money.</p></div>
      </section>
      <section className={card}><CardHead title="Contributing factors" subtitle="Positive weights raise the illustrative score." />
        <div className="divide-y divide-line px-5 pb-4">{model.factors.map(f => <div className="flex items-center justify-between gap-3 py-3 text-sm" key={f.title}><div><h3 className="font-semibold">{f.title}</h3><p className="text-muted">{f.signal}</p></div><Badge tone={f.weight > .7 ? 'amber' : 'blue'}>{f.weight >= 0 ? '+' : ''}{f.weight.toFixed(2)}</Badge></div>)}</div>
      </section>
    </div>
    <Method title="Methodology and limitations">This is a deterministic demo, not a trained AI or a backtested forecast. A logistic transformation converts a baseline and weighted inputs—30-day volatility, benchmark-relative momentum, incoming dependency strength, scenario and horizon—into a score from 0 to 100. Weekly trend points rerun the same formula over earlier synthetic observations. Verified links indicate provenance in the demo dataset only, not forecast reliability.</Method></>}
  </div>
}

export function PortfolioAnalysisView({ holdings, scenario, picker, dark }: { holdings: Holding[]; scenario: Scenario; picker: ReactNode; dark: boolean }) {
  const [days, setDays] = useState(90)
  const model = useMemo(() => riskService.overview(holdings, new Date()), [holdings])
  const series = model.series.slice(-days)
  const performance = model.total ? model.total / series[0].value - 1 : 0
  const largest = model.total ? Math.max(...holdings.map(holdingValue)) / model.total : 0
  const concentration = model.total ? holdings.reduce((sum, h) => sum + (holdingValue(h) / model.total) ** 2, 0) : 0
  const loss = scenarioResults(holdings, scenario).loss
  const positions = holdings.map(h => ({ ...h, value: holdingValue(h), basis: h.shares * (h.cost ?? sampleCost(h.id)) })).sort((a, b) => b.value - a.value)
  const basis = positions.reduce((s, h) => s + h.basis, 0), pnl = model.total - basis
  return <div className="grid gap-5">
    <section className={`${card} flex flex-wrap items-end gap-3 p-4 sm:p-5`}>{picker}<Field label="Growth period"><select className={control} value={days} onChange={e => setDays(+e.target.value)}>{[30, 60, 90].map(n => <option key={n} value={n}>{n} days</option>)}</select></Field></section>
    {holdings.length ? <>
      <div className={metrics}>
        <Metric label="Market value" value={money(model.total)} detail={`${holdings.length} holdings · Fictional close`} icon={BriefcaseBusiness} />
        <Metric label={`${days}-day growth`} value={signed(performance)} detail="Based on the current share counts" icon={ChartNoAxesCombined} />
        <Metric label="Unrealised profit / loss" value={money(pnl)} detail={`${signed(pnl / basis)} vs ${money(basis)} cost basis`} icon={ArrowUpRight} warning={pnl < 0} />
        <Metric label="Annualised volatility" value={percent(volatility(series.map(p => p.value)))} detail={`Estimated from ${days}-day synthetic price history`} icon={Activity} />
      </div>
      <div className={split}>
        <section className={card}><CardHead title="Portfolio growth" subtitle="Value of today’s holdings across the selected period." /><RiskChart kind="line" dark={dark} values={series.map(p => p.value)} labels={series.map(p => p.date)} description={`Portfolio value from ${money(series[0].value)} on ${series[0].date} to ${money(model.total)} on ${series.at(-1)!.date}.`} /></section>
        <section className={card}><CardHead title="Sector allocation" subtitle="Weights by current market value." /><div className="space-y-4 px-5 pb-5">{model.sectors.map(s => <div key={s.name}><div className="mb-1 flex justify-between gap-2 text-sm"><span className="font-medium">{s.name}</span><strong>{percent(s.weight)}</strong></div><div className="h-2 rounded-full bg-depth" aria-hidden="true"><div className="h-full rounded-full bg-primary" style={{ width: `${s.weight * 100}%` }} /></div></div>)}</div></section>
        <section className={card}><CardHead title="Holding-level profit / loss" subtitle="Current market value less cost basis, before fees and taxes." />
          <div className="divide-y divide-line px-5 pb-4">{positions.map(h => <div key={h.id} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 py-3 text-sm"><div><h3 className="font-semibold">{company(h.id).name}</h3><p className="text-muted">{money(h.basis)} cost · {percent(h.value / model.total)} weight</p></div><p className={`text-right font-semibold ${tone(h.value - h.basis)}`}>{money(h.value - h.basis)}</p></div>)}</div>
        </section>
        <section className={card}><CardHead title="Risk and concentration" subtitle="Position and scenario sensitivities." /><dl className="divide-y divide-line px-5 pb-4 text-sm">{[
          ['Largest holding', `${positions[0].id} · ${percent(largest)}`], ['Concentration index', concentration.toFixed(2)], ['Largest sector', `${model.sectors[0].name} · ${percent(model.sectors[0].weight)}`], ['Estimated shock loss', `${money(loss)} · ${percent(loss / model.total)}`],
        ].map(([label, value]) => <div key={label} className="flex flex-wrap justify-between gap-2 py-3"><dt className="text-muted">{label}</dt><dd className="font-semibold">{value}</dd></div>)}</dl><p className="border-t border-line px-5 py-3 text-sm text-muted">The concentration index sums squared position weights (1.00 means a single holding). Shock: {scenario.type} at {company(scenario.origin).name}.</p></section>
      </div>
    </> : <section className={card}><CardHead title="No holdings to analyse" subtitle="Add holdings in My Portfolio or select another portfolio." /></section>}
  </div>
}

function Histogram({ values, total }: { values: number[]; total: number }) {
  const [observation, setObservation] = useState(0)
  const lo = values[0], hi = values.at(-1)!, span = hi - lo
  const bins = Array.from({ length: span ? 16 : 1 }, () => 0)
  values.forEach(n => { bins[span ? Math.min(15, Math.floor((n - lo) / span * 16)) : 0]++ })
  const peak = Math.max(...bins)
  const selected = Math.min(observation, bins.length - 1)
  const reading = `${money(lo + selected * span / bins.length)} to ${money(lo + (selected + 1) * span / bins.length)}: ${bins[selected]} paths`
  return <div className="px-5 pb-5">
    <div role="img" aria-label={`Ending values range from ${money(lo)} to ${money(hi)}. Bin counts from lowest to highest: ${bins.join(', ')}.`}>
      <div className="flex h-46 items-end gap-1 border-b border-line" aria-hidden="true">{bins.map((n, i) => {
        const mid = lo + (i + .5) * span / bins.length
        return <div key={i} title={`${money(lo + i * span / bins.length)} to ${money(lo + (i + 1) * span / bins.length)}: ${n} paths`} className={`max-w-20 flex-1 rounded-t-sm ${mid < total ? 'bg-warn' : 'bg-primary'}`} style={{ height: `${n / peak * 100}%`, opacity: selected === i ? 1 : .65 }} />
      })}</div>
      <div className="mt-2 flex justify-between gap-2 font-mono text-xs text-muted" aria-hidden="true"><span>{compact(lo)}</span>{span > 0 && <><span>{compact((hi + lo) / 2)}</span><span>{compact(hi)}</span></>}</div>
    </div>
    <label className="mt-3 grid min-h-11 gap-1 text-sm text-muted">Inspect ending value range
      <input type="range" min={0} max={bins.length - 1} value={selected} aria-valuetext={reading} onChange={e => setObservation(+e.target.value)} className="w-full min-w-0 accent-primary" />
      <output>{reading}</output>
    </label>
    <p className="mt-3 text-sm text-muted">Bar height shows path count. Amber marks bins with a midpoint below the starting value.</p>
  </div>
}

export function MonteCarloView({ total, picker }: { total: number; picker: ReactNode }) {
  const [draft, setDraft] = useState(defaultPathConfig)
  const [config, setConfig] = useState(defaultPathConfig)
  const result = useMemo(() => simulatePaths(total, config), [total, config])
  const changed = Object.keys(config).some(key => config[key as keyof typeof config] !== draft[key as keyof typeof draft])
  return <div className="grid gap-5">
    <section className={card}><CardHead title="Simulation inputs" subtitle="The demo uses an assumption-based model, not the Python historical block bootstrap."><Badge>Starting value: {money(total)}</Badge></CardHead>
      <form className="grid items-end gap-3 px-5 pb-5 sm:grid-cols-2 lg:grid-cols-3" onSubmit={e => { e.preventDefault(); setConfig(draft) }}>
        {picker}
        <Field label="Time horizon"><select className={control} value={draft.months} onChange={e => setDraft({ ...draft, months: +e.target.value })}>{[3, 6, 12, 24, 36].map(n => <option key={n} value={n}>{n} months</option>)}</select></Field>
        <Field label="Number of paths"><select className={control} value={draft.count} onChange={e => setDraft({ ...draft, count: +e.target.value })}>{[250, 500, 1000, 2500, 5000].map(n => <option key={n}>{n}</option>)}</select></Field>
        <Field label="Expected annual return (%)"><input className={control} required min="-80" max="100" step=".1" type="number" value={Number.isNaN(draft.drift) ? '' : draft.drift} onChange={e => setDraft({ ...draft, drift: e.target.valueAsNumber })} /></Field>
        <Field label="Annual volatility (%)"><input className={control} required min="0" max="100" step=".1" type="number" value={Number.isNaN(draft.vol) ? '' : draft.vol} onChange={e => setDraft({ ...draft, vol: e.target.valueAsNumber })} /></Field>
        <Field label="Tail confidence level"><select className={control} value={draft.confidence} onChange={e => setDraft({ ...draft, confidence: +e.target.value })}>{[90, 95, 99].map(n => <option key={n} value={n}>{n}%</option>)}</select></Field>
        <div className="flex flex-wrap items-center gap-3 sm:col-span-2 lg:col-span-3"><button type="submit" className={`${primary} disabled:saturate-0`} disabled={!total}><Activity size={16} /> Run simulation</button><p className="text-sm text-muted" role="status">{!total ? 'Add holdings to this portfolio to run a simulation.' : changed ? 'Inputs changed. Run simulation to update the results.' : `Results: ${config.count.toLocaleString('en-IN')} paths · ${config.months} months · ${config.drift}% return · ${config.vol}% volatility`}</p></div>
      </form>
    </section>
    {!!total && <>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <Metric label="Median ending value" value={money(result.median)} detail={`${signed(result.median / total - 1)} versus starting value`} icon={Activity} />
        <Metric label="95th percentile" value={money(result.percentilePaths.at(-1)![4])} detail="About 95% of endings are at or below this" icon={ArrowUpRight} />
        <Metric label="5th percentile" value={money(result.percentilePaths.at(-1)![0])} detail="About 5% of endings are at or below this" icon={ArrowDownRight} warning={result.percentilePaths.at(-1)![0] < total} />
        <Metric label="Chance of loss" value={percent(result.chance)} detail="Share of paths ending below starting value" icon={Activity} />
        <Metric label={`${config.confidence}% VaR`} value={money(result.var)} detail="Loss threshold at the selected confidence" icon={ShieldAlert} warning={result.var > 0} />
        <Metric label={`${config.confidence}% CVaR`} value={money(result.cvar)} detail="Average loss in the tail beyond the threshold" icon={ArrowDownRight} warning={result.cvar > 0} />
      </div>
      <div className={split}>
        <section className={card}><CardHead title="Portfolio outcome fan" subtitle="The line shows the median. The darker band spans the 25th–75th percentiles; the lighter band spans the 5th–95th." /><Lines series={[{ label: 'Median path', values: result.medianPath, color: 'var(--primary)' }]} bands={[{ lower: result.percentilePaths.map(p => p[0]), upper: result.percentilePaths.map(p => p[4]), opacity: .12 }, { lower: result.percentilePaths.map(p => p[1]), upper: result.percentilePaths.map(p => p[3]), opacity: .19 }]} labels={['Start', `Month ${Math.floor(config.months / 2)}`, `Month ${config.months}`]} format={compact} description={`Median ends at ${money(result.median)}. The central 90% of endings is bounded by ${money(result.percentilePaths.at(-1)![0])} and ${money(result.percentilePaths.at(-1)![4])}.`} /></section>
        <section className={card}><CardHead title="Ending value histogram" subtitle={`Distribution across all ${config.count.toLocaleString('en-IN')} paths.`} /><Histogram values={result.ends} total={total} /></section>
      </div>
    </>}
    <Method title="Simulation assumptions">A seeded geometric Brownian motion demo uses independent monthly shocks with constant annual return and volatility. It assumes no contributions, withdrawals, taxes or fees and does not model holdings separately or incorporate network shocks. VaR subtracts the lower-tail ending-value percentile from the starting value; CVaR uses the mean of the worst paths (rounded up to a whole path). Negative loss figures imply a gain. Bands summarize the simulated distribution, not limits on possible outcomes.</Method>
  </div>
}

export function WatchlistView({ inspect, openNews, universe, lists, setLists, updated }: { inspect: (id: string) => void; openNews: (id: string) => void; universe: Stock[]; lists: Watchlist[]; setLists: Dispatch<SetStateAction<Watchlist[]>>; updated: Date }) {
  const [listId, setListId] = useState(initialWatchlistEditor.listId)
  const [name, setName] = useState('')
  const [ticker, setTicker] = useState(initialWatchlistEditor.addId)
  const [alertId, setAlertId] = useState(initialWatchlistEditor.alertId)
  const [level, setLevel] = useState(initialWatchlistEditor.alertLevel)
  const [direction, setDirection] = useState<'above' | 'below'>('above')
  const [pair, setPair] = useState(initialWatchlistEditor.pair)
  const [message, setMessage] = useState('')
  const list = lists.find(l => l.id === listId) ?? lists[0]
  const activeAlertId = list.symbols.includes(alertId) ? alertId : list.symbols[0] ?? ''
  const quotes = useMemo(() => new Map(universe.map(stock => [watchKey(stock), stock])), [universe])
  const available = universe.filter(c => !list.symbols.includes(watchKey(c)))
  const activeTicker = available.some(c => watchKey(c) === ticker) ? ticker : available[0] ? watchKey(available[0]) : ''
  const left = list.symbols.includes(pair[0]) ? pair[0] : list.symbols[0]
  const rightChoices = list.symbols.filter(id => id !== left)
  const right = rightChoices.includes(pair[1]) ? pair[1] : rightChoices[0]
  const comparisons = sharedCloses(quotes.get(left)?.history ?? [], quotes.get(right)?.history ?? [])
  const comparisonSeries = (['left','right'] as const).map((side, i) => ({ label: i ? quotes.get(right)?.symbol ?? right : quotes.get(left)?.symbol ?? left, color: i ? 'var(--warn)' : 'var(--primary)', dashed: !!i, values: comparisons.map(p => p[side] / comparisons[0][side] - 1) }))
  const companyOptions = (ids: string[]) => ids.map(id => <option key={id} value={id}>{quotes.get(id)?.name ?? id}</option>)
  const relatedNews = newsArticles.filter(a => list.symbols.includes(a.companyId))
  const update = (changes: Partial<Watchlist>) => setLists(all => all.map(l => l.id === list.id ? { ...l, ...changes } : l))
  function editAlert(id: string, source = list) {
    setAlertId(id); setDirection(source.alerts[id]?.direction ?? 'above'); setLevel(source.alerts[id] ? String(source.alerts[id].target) : '')
  }
  function choose(next: Watchlist) {
    setListId(next.id); setName(''); editAlert(next.symbols[0] ?? '', next); setMessage('')
  }
  function saveList(mode: 'new' | 'rename') {
    if (!name.trim()) return setMessage('Enter a watchlist name first.')
    if (lists.some(l => (mode === 'new' || l.id !== list.id) && l.name.toLowerCase() === name.trim().toLowerCase())) return setMessage('That watchlist name is already in use.')
    if (mode === 'new') {
      const next = { id: crypto.randomUUID(), name: name.trim(), symbols: [], alerts: {} }
      setLists(all => [...all, next]); choose(next)
    } else { update({ name: name.trim() }); setName('') }
    setMessage(mode === 'new' ? 'Watchlist created.' : 'Watchlist renamed.')
  }
  return <div className="grid gap-5">
    <section className={card}><CardHead title="Watchlist workspace" subtitle={`${lists.length} ${lists.length === 1 ? 'list' : 'lists'} · Alerts and lists last for this session`}><Badge><Bell size={14} /> Snapshot prices</Badge></CardHead>
      <div className="grid items-end gap-3 px-5 pb-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto]">
        <Field label="Active watchlist"><select className={control} value={list.id} onChange={e => choose(lists.find(l => l.id === e.target.value)!)}>{lists.map(l => <option key={l.id} value={l.id}>{l.name}</option>)}</select></Field>
        <Field label="Watchlist name"><input className={control} maxLength={45} placeholder="e.g. Earnings watch" value={name} onChange={e => setName(e.target.value)} /></Field>
        <div className="flex flex-wrap gap-2"><button className={primary} onClick={() => saveList('new')}><Plus size={16} /> New list</button><button className={secondary} onClick={() => saveList('rename')}>Rename</button><button className={`${secondary} text-risk disabled:text-muted`} disabled={lists.length < 2} onClick={() => { setLists(all => all.filter(l => l.id !== list.id)); choose(lists.find(l => l.id !== list.id)!); setMessage(`${list.name} removed.`) }}>Remove list</button></div>
        <p className="text-sm text-muted lg:col-span-3" role="status">{message}</p>
      </div>
    </section>
    <div className={split}>
      <div className="grid min-w-0 gap-5">
        <section className={card}><CardHead title={list.name} subtitle={`${list.symbols.length} tracked · Up to 30 embedded sessions · Catalog or demo quotes`} />
          <form className="flex flex-wrap items-end gap-2 px-5 pb-3" onSubmit={e => { e.preventDefault(); if (activeTicker) { update({ symbols: [...list.symbols, activeTicker] }); if (!list.symbols.length) editAlert(activeTicker); setMessage(`${quotes.get(activeTicker)?.name ?? activeTicker} added to ${list.name}.`) } }}>
            <div className="min-w-0 flex-1"><Field label="Company to track"><select className={`${control} w-full`} value={activeTicker} disabled={!activeTicker} onChange={e => setTicker(e.target.value)}>{activeTicker ? companyOptions(available.map(watchKey)) : <option value="">All companies tracked</option>}</select></Field></div><button className={`${secondary} disabled:text-muted`} disabled={!activeTicker}><Plus size={16} /> Add company</button>
          </form>
          <div className="divide-y divide-line px-5 pb-4">{list.symbols.map(id => {
            const quote = quotes.get(id), prices = quote?.history.slice(-30).map(p => p.close) ?? []
            const name = quote?.name ?? id
            return <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-2 text-sm" key={id}>
              <div className="min-w-32 flex-1"><button className="min-h-11 text-left font-semibold text-primary hover:underline" onClick={() => inspect(id)} disabled={!quote}>{name}</button><p className="text-muted">{quote ? `${quote.exchanges.join(' / ')}: ${quote.symbol}` : 'Not in loaded catalog'}</p></div>
              {prices.length >= 2 && <Sparkline values={prices} label={`${quote?.symbol ?? id} price trend: ${signed(prices.at(-1)! / prices[0] - 1)}`} />}
              <div className="min-w-18 text-right"><p className={`${figure} font-medium`}>{quote?.price != null ? money(quote.price) : '—'}</p><p className={quote?.move == null ? 'text-muted' : tone(quote.move)}>{quote?.move != null ? `${signed(quote.move)} session` : 'No change available'}</p></div>
              <button className={`${iconButton} text-risk`} aria-label={`Remove ${name} from watchlist`} onClick={() => { const { [id]: removed, ...alerts } = list.alerts; update({ symbols: list.symbols.filter(s => s !== id), alerts }); if (activeAlertId === id) editAlert(list.symbols.find(s => s !== id) ?? ''); setMessage(`${name} removed from ${list.name}.`) }}><X size={17} /></button>
            </div>
          })}{!list.symbols.length && <p className="py-4 text-sm text-muted">Add a company to start tracking this list.</p>}</div>
        </section>
        <section className={card}><CardHead title="Company comparison" subtitle="Compare returns from a common starting date across up to 30 shared sessions." />
          {left && right ? <>
            <div className="grid gap-3 px-5 pb-4 sm:grid-cols-2">
              <Field label="First company"><select className={control} value={left} onChange={e => setPair([e.target.value, right])}>{companyOptions(list.symbols)}</select></Field>
              <Field label="Second company"><select className={control} value={right} onChange={e => setPair([left, e.target.value])}>{companyOptions(rightChoices)}</select></Field>
            </div>
            {comparisons.length >= 2 ? <><div className="mb-3 flex flex-wrap gap-2 px-5">{comparisonSeries.map((s, i) => <Badge key={i} tone={i ? 'amber' : 'blue'}>{s.label} · {signed(s.values.at(-1)!)}{i ? ' · dashed' : ''}</Badge>)}</div>
            <Lines series={comparisonSeries} labels={[comparisons[0].date, comparisons.at(-1)!.date]} format={percent} description={comparisonSeries.map(s => `${s.label}: ${signed(s.values.at(-1)!)} over ${comparisons.length} shared sessions`).join(', ')} /></> : <p className="px-5 pb-5 text-sm text-muted">These securities need at least two shared price dates to compare.</p>}
          </> : <p className="px-5 pb-5 text-sm text-muted">Track at least two companies to compare them.</p>}
        </section>
      </div>
      <div className="grid min-w-0 gap-5">
        <section className={card}><CardHead title="Price alerts" subtitle="Checked against the loaded close. Matching thresholds appear in this session’s inbox; there is no live monitoring." />
          {list.symbols.length ? <form className="grid gap-3 px-5 pb-4" onSubmit={e => { e.preventDefault(); update({ alerts: { ...list.alerts, [activeAlertId]: { direction, target: Number(level) } } }); setMessage(`Price alert saved for ${activeAlertId}.`) }}>
            <Field label="Alert company"><select className={control} value={activeAlertId} onChange={e => editAlert(e.target.value)}>{companyOptions(list.symbols)}</select></Field>
            <div className="grid grid-cols-2 gap-2"><Field label="Condition"><select className={control} value={direction} onChange={e => setDirection(e.target.value as typeof direction)}><option value="above">At or above</option><option value="below">At or below</option></select></Field><Field label="Target price (₹)"><input className={control} required type="number" min=".01" max="10000000" step=".01" value={level} onChange={e => setLevel(e.target.value)} /></Field></div>
            <button className={secondary}><Bell size={16} /> Save alert</button>
          </form> : <p className="px-5 pb-4 text-sm text-muted">Track a company to create an alert.</p>}
          <div className="divide-y divide-line px-5 pb-3">{Object.entries(list.alerts).map(([id, alert]) => {
            const price = quotes.get(id)?.price ?? null, triggered = thresholdMet(price, alert), ticker = quotes.get(id)?.symbol ?? id
            return <div className="flex flex-wrap items-center gap-2 border-t border-line py-2 text-sm" key={id}><div className="min-w-28 flex-1"><button className="block min-h-11 text-left font-semibold text-primary" onClick={() => editAlert(id)}>{ticker} · {alert.direction === 'above' ? '≥' : '≤'} {money(alert.target)}</button><Badge tone={triggered ? 'amber' : 'blue'}>{price === null ? 'No closing price' : triggered ? 'Threshold met' : 'Not met'}</Badge></div><button className={iconButton} aria-label={`Remove ${ticker} price alert`} onClick={() => { const { [id]: removed, ...alerts } = list.alerts; update({ alerts }); if (activeAlertId === id) setLevel(''); setMessage(`${ticker} alert removed.`) }}><X size={16} /></button></div>
          })}</div>
        </section>
        <section className={card}><CardHead title="Watchlist news" subtitle="Fictional briefings about the companies on this list."><Badge>Mock news</Badge></CardHead>
          <div className="divide-y divide-line px-5 pb-4">{relatedNews.map(article => <div key={article.id} className="py-2 text-sm"><button className="min-h-11 text-left font-semibold text-primary hover:underline" onClick={() => openNews(article.id)}>{article.headline}</button><p className="text-muted">{marketDate(new Date(+updated - article.hoursAgo * 3600000))} · {article.sentiment}</p></div>)}{!relatedNews.length && <p className="pb-2 text-sm text-muted">No mock events match the securities in this list.</p>}</div>
        </section>
      </div>
    </div>
  </div>
}
