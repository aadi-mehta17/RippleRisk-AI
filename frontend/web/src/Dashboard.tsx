import { useId, useMemo, useState, type ReactNode } from 'react'
import { Activity, ArrowDownRight, ArrowRight, ArrowUpRight, Bell, Bookmark, BriefcaseBusiness, ChevronDown, CircleAlert, Clock3, FileText, GitFork, Network, Plus, Search, Shield, Sparkles, TrendingUp, Zap } from 'lucide-react'
import { company, money, percent, portfolioRiskIndex, riskService, type Holding, type Impact, type Link, type Scenario } from './risk-service'
import { Sparkline, movement } from './MarketDirectory'
import { indices, marketDate, newsArticles, pct, plain, riskLevel, watchKey, type Stock } from './market-service'
import { Badge, card, control, figure, riskTone } from './dashboard-ui'

export const panel = card
const linkButton = 'inline-flex min-h-11 items-center gap-2 rounded-md text-sm font-semibold text-primary hover:underline'
const signed = (value: number, format: (n: number) => string) => `${value > 0 ? '+' : value < 0 ? '−' : ''}${format(Math.abs(value))}`
const indianTime = new Intl.DateTimeFormat('en-IN', { hour: 'numeric', minute: '2-digit', timeZone: 'Asia/Kolkata' })
const axisMoney = (n: number) => Math.abs(n) >= 1e7 ? `₹${plain.format(n / 1e7)} Cr` : Math.abs(n) >= 1e5 ? `₹${plain.format(n / 1e5)} L` : money(n)
export const snapshotTime = (date: Date) => `${indianTime.format(date)} IST`
export type RiskAlert = { id?: string; title: string; detail: string; type: 'high' | 'watch' | 'info'; area: 'simulator' | 'portfolio' | 'network' | 'watchlists' }
type Destination = 'simulator' | 'portfolio' | 'network' | 'analytics' | 'reports' | 'assistant' | 'companies' | 'news' | 'heatmap' | 'watchlists'
type Props = {
  holdings: Holding[]; portfolioName: string; scenario: Scenario; impacts: Impact[]; previewLinks: Link[]; loss: number; updated: Date; alerts: RiskAlert[];
  watchlist: string[]; watchUniverse: Stock[]; watchlistName: string; onWatch: (id: string) => void; onNavigate: (next: Destination) => void; onCompany: (id: string) => void; onNode: (id: string) => void; onNews: (id: string) => void;
}

function PanelHeading({ title, description, children, icon: Icon }: { title: string; description?: string; children?: ReactNode; icon?: typeof Activity }) {
  return <div className="flex flex-wrap items-center justify-between gap-2 px-4 pt-4 sm:px-5"><div className="min-w-0"><h2 className="flex items-center gap-2 text-[18px] leading-snug font-semibold tracking-[-.025em]">{Icon && <Icon size={17} className="shrink-0 text-primary" />}{title}</h2>{description && <p className="mt-1 text-sm text-muted">{description}</p>}</div>{children}</div>
}

const contours = [
  'M-328 0C-307-81-190-143-81-124C-6-111 2-140 76-128C173-111 202-58 269-30C330-5 349 68 258 103C179 132 138 93 66 116C-48 153-78 95-173 108C-270 123-350 80-328 0Z',
  'M-230 0C-212-52-153-83-70-79C-17-76 16-95 70-76C122-57 139-31 184-11C242 14 220 68 161 69C108 70 80 56 35 75C-20 96-58 65-109 68C-174 73-246 52-230 0Z',
]
function DepthChart({ scenario, impacts, links, holdings, onOpen, compact = false }: { scenario: Scenario; impacts: Impact[]; links: Link[]; holdings: Holding[]; onOpen?: (id: string) => void; compact?: boolean }) {
  const uid = useId()
  const origin = scenario.origin
  const unique = [...new Set([origin, ...impacts.map(i => i.id), ...links.flatMap(l => [l.from, l.to]), ...holdings.map(h => h.id)])].slice(0, 7)
  const coords = compact ? [[315, 200], [130, 105], [148, 293], [510, 121], [476, 292], [304, 67], [584, 224]] : [[337, 175], [169, 81], [177, 265], [529, 100], [502, 270], [371, 54], [616, 209]]
  const map = new Map(unique.map((id, i) => [id, coords[i]]))
  const shownLinks = links.filter(l => map.has(l.from) && map.has(l.to))
  const owned = new Set(holdings.map(h => h.id))
  const text = compact ? 'var(--ink)' : '#e7f3f5', line = compact ? '#42798b' : '#84b9c6'
  return <svg viewBox="0 0 680 345" className="block size-full" role={onOpen ? 'group' : 'img'} aria-label="Company shock map. Rings indicate stress; double outlines indicate holdings.">
    <defs>
      <pattern id={`${uid}-grid`} width="23" height="23" patternUnits="userSpaceOnUse"><path d="M23 0H0V23" fill="none" stroke={line} strokeOpacity=".09" /><circle cx="1" cy="1" r="1" fill={line} fillOpacity=".24" /></pattern>
      <marker id={`${uid}-arrow`} viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="m1 1 6 3-6 3" fill="none" stroke={line} strokeWidth="1.1" /></marker>
    </defs>
    <rect width="680" height="345" fill={`url(#${uid}-grid)`} opacity={compact ? .72 : 1} />
    <g fill="none" stroke={line} strokeWidth="1" strokeOpacity={compact ? '.26' : '.30'}>
      {Array.from({ length: 10 }, (_, i) => <path key={i} d={contours[0]} transform={`translate(${compact ? 310 : 342} ${compact ? 195 : 171}) rotate(-19) scale(${.44 + i * .136})`} vectorEffect="non-scaling-stroke" />)}
      {[1, 2, 3, 4, 5].map(i => <path key={i} d={contours[1]} transform={`translate(664 292) rotate(-24) scale(${.22 + i * .18})`} vectorEffect="non-scaling-stroke" />)}
    </g>
    <g fill={text} opacity=".82" fontSize="13" letterSpacing="2.5"><text x="35" y="29">RELATIONSHIP MAP</text><text x="550" y="28">FIG. 01</text><text x="576" y="320">N ↑</text></g>
    {shownLinks.map(l => {
      const [x, y] = map.get(l.from)!, [a, b] = map.get(l.to)!
      const distance = Math.hypot(a - x, b - y), dx = (a - x) / distance, dy = (b - y) / distance
      const start = l.from === origin ? 26 : 15, end = l.to === origin ? 28 : 17
      return <path key={l.id} d={`M${x + dx * start} ${y + dy * start} Q${(x + a) / 2 - dy * 13} ${(y + b) / 2 + dx * 13} ${a - dx * end} ${b - dy * end}`} fill="none" stroke={line} strokeWidth="1.5" strokeOpacity=".77" strokeDasharray={l.type === 'Credit' ? '5 4' : l.type === 'Customer' ? '2 4' : undefined} markerEnd={`url(#${uid}-arrow)`} />
    })}
    {unique.map(id => {
      const [x, y] = map.get(id)!, epicentre = id === origin, active = impacts.some(i => i.id === id), isOwned = owned.has(id)
      const color = epicentre ? (compact ? 'var(--risk)' : '#ff9e92') : active ? (compact ? 'var(--warn)' : '#f1c684') : (compact ? 'var(--primary)' : '#a9d5dd')
      return <g key={id} transform={`translate(${x} ${y})`} role={onOpen ? 'button' : undefined} tabIndex={onOpen ? 0 : undefined} aria-label={onOpen ? `${company(id).name}${epicentre ? ', shock origin' : active ? ', affected' : ''}${isOwned ? ', portfolio holding' : ''}` : undefined} className={onOpen ? 'cursor-pointer outline-offset-[-2px]' : undefined} onClick={() => onOpen?.(id)} onKeyDown={e => { if (onOpen && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); onOpen(id) } }}>
        {active && (epicentre ? [33, 43, 54] : [20, 26]).map((r, i) => <circle key={r} r={r} fill="none" stroke={color} strokeOpacity={.54 - i * .12} />)}
        <circle r={epicentre ? 23 : 13} fill={compact ? 'var(--depth)' : '#173f50'} stroke={color} strokeWidth={isOwned ? 2.2 : 1.4} />
        {isOwned && <circle r={epicentre ? 19 : 10} stroke={color} fill="none" strokeOpacity=".63" />}
        {epicentre ? <path d="M3-10-6 2h6l-2 8L7-2H1z" fill={color} /> : active ? <path d="M0-4v5m0 3v.5" stroke={color} strokeWidth="1.7" strokeLinecap="round" /> : <circle r="3" fill={color} />}
        <text y={epicentre ? 71 : 45} textAnchor="middle" fill={text} fontSize="17" fontWeight={epicentre ? 600 : 500} paintOrder="stroke" stroke={compact ? 'var(--depth)' : '#143647'} strokeWidth="4">{company(id).name}</text>
        {epicentre && <text y="90" textAnchor="middle" fill={color} fontSize="12" fontWeight="600" letterSpacing="1.6">SHOCK ORIGIN</text>}
        {onOpen && <circle r="24" fill="transparent" />}
      </g>
    })}
  </svg>
}

function Performance({ series, total, invested, benchmark }: { series: ReturnType<typeof riskService.overview>['series']; total: number; invested: number; benchmark: number[] }) {
  const [range, setRange] = useState(30)
  const [hover, setHover] = useState<number | null>(null)
  const [kind, setKind] = useState('Area')
  const uid = useId()
  const shown = series.slice(-range)
  const reference = benchmark.slice(-range).map(n => shown[0].value * n / benchmark.at(-range)!)
  const low = Math.min(invested, ...reference, ...shown.map(p => p.value)), high = Math.max(invested, ...reference, ...shown.map(p => p.value)), span = Math.max(high - low, 1)
  const from = low - span * .13, to = high + span * .16
  const width = 620, height = 168
  const points = shown.map((p, i) => ({ x: i * width / (shown.length - 1), y: (to - p.value) / (to - from) * height }))
  const line = points.map((p, i) => `${i ? 'L' : 'M'}${p.x.toFixed(2)} ${p.y.toFixed(2)}`).join(' ')
  const selected = hover === null ? points.length - 1 : Math.min(hover, points.length - 1), point = points[selected]
  const change = shown[0]?.value ? total / shown[0].value - 1 : 0
  const ticks = [4, 57, 112, 166]
  return <section className={panel}>
    <PanelHeading title="Portfolio performance" description="Historical value of today’s holdings · illustrative">
      <div className="flex flex-wrap gap-2"><div aria-label="Chart period" role="group" className="flex rounded-lg border border-line bg-depth px-0.5">{[[2, '1D'], [7, '1W'], [30, '1M'], [90, '3M']].map(([days, label]) => <button key={label} aria-pressed={range === days} className={`min-h-11 min-w-11 rounded-md text-sm font-semibold ${range === days ? 'bg-surface text-primary shadow-sm' : 'text-muted hover:text-ink'}`} onClick={() => { setHover(null); setRange(Number(days)) }}>{label}</button>)}</div><select aria-label="Performance chart type" className={control} value={kind} onChange={e => setKind(e.target.value)}><option>Area</option><option>Line</option></select></div>
    </PanelHeading>
    {!total ? <p className="m-5 min-h-44 rounded-lg bg-depth p-4 text-sm text-muted">Insufficient data. Add a holding to see its historical value.</p> : !Number.isFinite(from) ? <p role="alert" className="p-5 text-sm text-risk">Could not plot this snapshot. Try refreshing the mock data.</p> : <div className="px-4 pt-4 pb-4 sm:px-5">
      <div className="mb-5 flex flex-wrap items-end justify-between gap-3 border-b border-line pb-3"><div className="min-w-0"><p className="text-sm text-muted">{shown[selected].date} · Selected value</p><strong className={`${figure} text-2xl font-medium wrap-anywhere sm:text-[28px]`}>{money(shown[selected].value)}</strong></div><div className="text-sm sm:text-right"><strong className={`${figure} ${change < 0 ? 'text-risk' : 'text-gain'}`}>{signed(change, percent)}</strong><p className="text-muted">{range === 2 ? 'Since prior close' : `Over ${range} observations`}</p></div></div>
      <div className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3">
        <div aria-hidden="true" className="grid h-44 grid-cols-1 grid-rows-1 text-right font-mono text-xs whitespace-nowrap text-muted sm:h-52">{ticks.map(y => <span key={y} style={{ top: `${y / height * 100}%` }} className="relative col-start-1 row-start-1 self-start -translate-y-1/2">{axisMoney(to - (to - from) * y / height)}</span>)}</div>
        <svg viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" className="h-44 w-full overflow-visible sm:h-52" role="img" aria-label={`Mock portfolio performance from ${money(shown[0].value)} to ${money(total)}`} onPointerMove={e => { if (e.pointerType !== 'touch') { const rect = e.currentTarget.getBoundingClientRect(); setHover(Math.max(0, Math.min(points.length - 1, Math.round((e.clientX - rect.left) / rect.width * (points.length - 1))))) } }} onPointerLeave={() => setHover(null)}>
          <defs><linearGradient id={`${uid}-fill`} x1="0" x2="0" y1="0" y2="1" gradientUnits="objectBoundingBox"><stop stopColor="var(--primary)" stopOpacity=".18" /><stop offset="1" stopColor="var(--primary)" stopOpacity=".015" /></linearGradient></defs>
          {ticks.map(y => <line key={y} x1="0" x2={width} y1={y} y2={y} stroke="var(--chart-grid)" vectorEffect="non-scaling-stroke" strokeDasharray="3 4" />)}
          {kind === 'Area' && <path d={`${line} L${width} ${height} L0 ${height}Z`} fill={`url(#${uid}-fill)`} />}
          <path d={line} fill="none" stroke="var(--primary)" strokeWidth="2.35" vectorEffect="non-scaling-stroke" strokeLinejoin="round" />
          <polyline points={reference.map((n,i) => `${points[i].x},${(to-n)/(to-from)*height}`).join(' ')} fill="none" stroke="var(--ai)" strokeWidth="1.7" strokeDasharray="6 4" vectorEffect="non-scaling-stroke" />
          <line x2={width} y1={(to-invested)/(to-from)*height} y2={(to-invested)/(to-from)*height} stroke="var(--muted)" strokeDasharray="2 5" vectorEffect="non-scaling-stroke" />
          <line x1={point.x} x2={point.x} y1={point.y} y2={height} stroke="var(--primary)" strokeOpacity=".55" strokeDasharray="3 4" vectorEffect="non-scaling-stroke" />
          <path d={`M${point.x} ${point.y}h.01`} stroke="var(--primary)" strokeWidth="8" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
        </svg>
        <div className="col-start-2 mt-2 flex justify-between gap-2 text-xs text-muted">{(shown.length > 2 ? [0, .5, 1] : [0, 1]).map(f => <span className={f === .5 ? 'hidden min-[400px]:inline' : undefined} key={f}>{shown[Math.round((shown.length - 1) * f)].date}</span>)}</div>
      </div>
      <div className="mt-4 flex flex-wrap gap-x-4 gap-y-2 text-sm text-muted"><span className="inline-flex items-center gap-2"><i className="w-4 border-t-2 border-primary" />Portfolio</span><span className="inline-flex items-center gap-2"><i className="w-4 border-t-2 border-dashed border-ai" />Equal-weight demo benchmark</span><span className="inline-flex items-center gap-2"><i className="w-4 border-t-2 border-dotted border-muted" />Invested {money(invested)}</span></div>
      <label className="flex min-h-11 items-center gap-2 text-sm text-muted">Observation<input type="range" aria-valuetext={`${shown[selected].date}: ${money(shown[selected].value)}`} min={0} max={shown.length - 1} value={selected} onChange={e => setHover(+e.target.value)} className="min-w-0 flex-1 accent-primary" /></label>
    </div>}
  </section>
}

const allocationColors = ['#348567', '#8270b8', '#517bae', '#c2883d', '#8b9b48', '#438c96', '#ae657c', '#687b79', '#996d50']
function Allocation({ sectors, invested }: { sectors: ReturnType<typeof riskService.overview>['sectors']; invested: number }) {
  const [active, setActive] = useState<string | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const selected = sectors.find(s => s.name === (preview ?? active))
  let offset = 0
  const segments = sectors.map(({ name, weight }, i) => { const start = offset; offset += weight * 100; return { name, start, size: weight * 100, color: allocationColors[i] } })
  return <section className={panel}><PanelHeading title="Sector allocation" description="How your portfolio is divided" />
    {!sectors.length ? <p className="m-5 min-h-40 rounded-lg bg-depth p-4 text-sm text-muted">No sectors to display. Add a holding to get started.</p> : <div className="@container px-4 pt-4 pb-5 sm:px-5"><div className="grid items-center gap-4 @min-[330px]:grid-cols-[120px_minmax(0,1fr)] @min-[420px]:grid-cols-[144px_minmax(0,1fr)]">
      <div className="relative mx-auto aspect-square w-full max-w-[144px]"><svg viewBox="0 0 112 112" className="size-full -rotate-90" aria-hidden="true"><circle cx="56" cy="56" r="45" pathLength="100" fill="none" stroke="var(--line)" strokeWidth="13" />{segments.map(s => <circle key={s.name} cx="56" cy="56" r="45" pathLength="100" fill="none" stroke={s.color} strokeWidth={selected?.name === s.name ? 17 : 13} strokeDasharray={`${Math.max(s.size - (segments.length > 1 ? .85 : 0), 0)} ${100}`} strokeDashoffset={-s.start} opacity={selected && selected.name !== s.name ? .24 : 1} className="transition-[opacity,stroke-width] duration-200" />)}</svg>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center"><strong className={`${figure} text-sm leading-none font-medium`}>{selected ? percent(selected.weight) : axisMoney(invested)}</strong><span className="mt-1 max-w-[87px] truncate text-sm text-muted">{selected ? selected.name : 'Invested'}</span></div></div>
      <ul aria-label="Sector weights" className="min-w-0">{sectors.map((s, i) => <li key={s.name}><button aria-pressed={active === s.name} onClick={() => { setPreview(null); setActive(active === s.name ? null : s.name) }} onPointerEnter={e => { if (e.pointerType === 'mouse') setPreview(s.name) }} onPointerLeave={() => setPreview(null)} onFocus={() => setPreview(s.name)} onBlur={() => setPreview(null)} className="flex min-h-11 w-full items-center justify-between gap-2 rounded-md px-1 text-left text-sm hover:bg-depth aria-pressed:bg-selected"><span className="flex min-w-0 items-center gap-2"><span aria-hidden className="size-2.5 shrink-0 rounded-sm" style={{ background: allocationColors[i] }} /><span>{s.name}</span></span><strong>{percent(s.weight)}</strong></button></li>)}</ul>
    </div></div>}
  </section>
}

function RiskGauge({ score }: { score: number }) {
  const palette = ['var(--gain)', 'var(--primary)', 'var(--warn)', 'var(--orange-risk)', 'var(--risk)']
  const point = Math.min(4, Math.floor(score / 20))
  return <svg aria-hidden="true" viewBox="0 0 68 35" className="h-8 w-14 shrink-0">
    {[29, 24, 19].map(r => <path key={r} d={`M${34-r} 32a${r} ${r} 0 0 1 ${2*r} 0`} fill="none" stroke="var(--line)" />)}
    <path d="M5 32a29 29 0 0 1 58 0" pathLength="100" fill="none" stroke={palette[point]} strokeWidth="2.6" strokeLinecap="round" strokeDasharray={`${score} 100`} className="transition-[stroke,stroke-dasharray] duration-200" />
    <circle cx="34" cy="32" r="2.4" fill={palette[point]} />
  </svg>
}

export default function Dashboard({ holdings, portfolioName, scenario, impacts, previewLinks, loss, updated, alerts, watchlist, watchUniverse, watchlistName, onWatch, onNavigate, onCompany, onNode, onNews }: Props) {
  const [moverTab, setMoverTab] = useState<'Gainers' | 'Losers' | 'Most active' | 'Volatility'>('Gainers')
  const [indexOffset, setIndexOffset] = useState(0)
  const [adding, setAdding] = useState(false)
  const [watchCandidate, setWatchCandidate] = useState('')
  const data = useMemo(() => riskService.overview(holdings, updated), [holdings, updated])
  const lossRate = data.total ? loss / data.total : 0
  const sufficient = holdings.length >= 2 && previewLinks.length > 0
  const risk = portfolioRiskIndex(lossRate, data.sectors[0]?.weight ?? 0)
  const riskLabel = riskLevel(risk)
  const metrics = [
    { label: 'Portfolio value', value: money(data.total), detail: data.total ? `${signed(data.overall,money)} vs. cost basis` : portfolioName, icon: BriefcaseBusiness },
    { label: "Today’s gain / loss", value: data.total ? signed(data.daily, money) : '—', detail: data.total ? `${signed(data.dailyRate, percent)} since previous close` : 'No holdings', icon: data.daily < 0 ? ArrowDownRight : TrendingUp, tone: data.total ? data.daily < 0 ? 'loss' : 'gain' : undefined },
    { label: 'Risk score', value: sufficient ? `${risk}/100` : '—', detail: sufficient ? `${riskLabel} · mock estimate` : 'Insufficient data', icon: Shield, tone: sufficient && risk >= 35 ? risk >= 70 ? 'loss' : 'warn' : undefined },
    { label: 'Risk alerts', value: `${alerts.length}`, detail: `${alerts.filter(a => a.type === 'high').length} high priority · current portfolio`, icon: Bell, tone: alerts.some(a => a.type === 'high') ? 'warn' : undefined },
  ]
  const movers = data.quotes.filter(c => moverTab === 'Gainers' ? c.move >= 0 : moverTab === 'Losers' ? c.move < 0 : true).sort((a, b) => moverTab === 'Gainers' ? b.move - a.move : moverTab === 'Losers' ? a.move - b.move : moverTab === 'Most active' ? b.activity - a.activity : b.swing - a.swing).slice(0, 4)
  const choices = watchUniverse.filter(c => !watchlist.includes(watchKey(c)))
  const watchQuotes = new Map(watchUniverse.map(stock => [watchKey(stock), stock]))
  const quick = [['Add holding', Plus, 'portfolio'], ['Analyze stock', Search, 'companies'], ['Set up simulation', Zap, 'simulator'], ['Explore network', Network, 'network'], ['Preview risk report', FileText, 'reports']] as const
  const benchmark = data.series.map((_, i) => data.quotes.reduce((sum,q) => sum + q.prices[i].price / q.prices[0].price, 0) / data.quotes.length)
  const invested = data.total - data.overall
  function quote(id: string, extra?: string) {
    const c = data.quotes.find(q => q.id === id)!
    return <button className="flex min-h-11 min-w-0 flex-1 items-center justify-between gap-2 text-left hover:text-primary" onClick={() => onCompany(id)}><span><strong className="block text-sm">{c.name}</strong><span className="text-sm text-muted">{c.exchange}: {c.id}{extra ? ` · ${extra}` : ''}</span></span><span className="hidden w-14 shrink-0 sm:block"><Sparkline values={c.prices.slice(-7).map(p => p.price)} negative={c.move < 0} label={`${id} trend`} /></span><span className="shrink-0 text-right"><strong className="block text-sm">{money(c.price)}</strong><span className={`text-sm font-medium ${movement(c.move)}`}>{pct(c.move)}</span></span></button>
  }

  return <div className="grid min-w-0 gap-5">
    <section aria-label="Portfolio metrics" className="grid grid-cols-2 gap-2.5 sm:gap-3 xl:grid-cols-[minmax(0,1.25fr)_repeat(3,minmax(0,1fr))]">
      {metrics.map(({ label, value, detail, icon: Icon, tone }, i) => <article key={label} className={`@container min-w-0 rounded-xl border p-3 sm:p-4 ${i === 0 ? 'col-span-2 border-[#355666] bg-ocean text-foam min-[480px]:col-span-1' : `${panel} ${i === 1 ? 'col-span-2 min-[480px]:col-span-1' : ''}`}`}>
        <h2 className={`flex items-start justify-between gap-2 text-sm leading-snug font-semibold ${i === 0 ? 'text-mist' : 'text-muted'}`}>{label}<Icon aria-hidden="true" size={17} className={`mt-0.5 shrink-0 ${i === 0 ? 'text-aqua' : 'text-primary'}`} /></h2>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-1"><p className={`${figure} text-[clamp(1.35rem,11cqi,2.35rem)] leading-tight font-medium wrap-anywhere ${tone === 'gain' ? 'text-gain' : tone === 'loss' ? 'text-risk' : tone === 'warn' ? 'text-warn' : ''}`}><span key={value} className="inline-block motion-safe:animate-value-in">{value}</span></p>{i === 2 && sufficient && <RiskGauge score={risk} />}</div><p className={`mt-1 text-sm leading-snug ${i === 0 ? 'text-mist' : 'text-muted'}`}>{i === 0 && portfolioName !== detail ? `${portfolioName} · ` : ''}{i === 2 && sufficient ? <><span className={`rounded px-1.5 py-0.5 text-xs font-semibold ${riskTone(risk)}`}>{riskLabel}</span> · Demo estimate</> : detail}</p>
      </article>)}
    </section>

    <section aria-labelledby="indices-title" className={panel}>
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 px-4 py-2.5 sm:px-5"><div className="flex flex-wrap items-center gap-2"><h2 id="indices-title" className="text-base font-semibold tracking-tight">Market indices</h2><Badge>Illustrative · Not live</Badge></div><label className="flex min-h-11 flex-wrap items-center gap-2 text-sm text-muted">Index snapshot<select className={control} value={indexOffset} onChange={e => setIndexOffset(+e.target.value)}>{[0,1,2,3,4].map(n => { const date = new Date(updated); date.setUTCDate(date.getUTCDate() - n); return <option value={n} key={n}>{marketDate(date)}</option> })}</select></label></div>
      <div className="grid snap-x auto-cols-[minmax(148px,1fr)] grid-flow-col divide-x divide-line overflow-x-auto border-t border-line" role="region" aria-label="Scrollable market indices" tabIndex={0}>{indices(indexOffset).map(index => <article key={index.name} className="min-w-0 snap-start px-4 py-3"><h3 className="text-sm font-semibold text-muted">{index.name}</h3><p className={`${figure} mt-1 text-lg font-medium`}>{plain.format(index.value)}</p><div className={`mt-0.5 flex flex-wrap gap-x-1.5 text-sm font-medium ${movement(index.change)}`}><span>{index.change >= 0 ? '+' : '−'}{plain.format(Math.abs(index.change))}</span><span>{pct(index.change / (index.value - index.change))}</span></div><div className="mt-1"><Sparkline values={index.points} negative={index.change < 0} label={`${index.name} illustrative trend`} /></div></article>)}</div>
    </section>

    <div className="grid items-start gap-5 min-[860px]:max-lg:grid-cols-[minmax(0,1.58fr)_minmax(0,1fr)] xl:grid-cols-[minmax(0,1.58fr)_minmax(0,1fr)]">
      <Performance series={data.series} total={data.total} invested={invested} benchmark={benchmark} />
      <Allocation sectors={data.sectors} invested={invested} />
    </div>

    <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1.58fr)_minmax(0,1fr)]">
      <section className={panel}><PanelHeading title="Network preview" description="Business relationships around your portfolio" icon={Network}><button className={linkButton} onClick={() => onNavigate('network')}>Explore network <ArrowUpRight size={15} /></button></PanelHeading>
        {previewLinks.length ? <div className="mx-4 mt-4 overflow-hidden rounded-lg border border-line bg-depth sm:mx-5"><div className="mx-auto max-w-[640px]"><DepthChart compact scenario={scenario} impacts={impacts} links={previewLinks} holdings={holdings} onOpen={onNode} /></div></div> : <p className="m-5 min-h-36 rounded-lg bg-depth p-4 text-sm text-muted">{holdings.length ? 'Insufficient data. No relationship data yet for your holdings.' : 'Add a holding to build a network preview.'}</p>}
        {previewLinks.length > 0 && <><p className="flex flex-wrap gap-x-4 gap-y-1 px-4 py-3 text-sm text-muted sm:px-5"><span>◎ Double outline: holding</span><span>⊙ Ring: modelled stress</span><span>→ Shock direction</span></p><details className="border-t border-line px-4 sm:px-5"><summary className="min-h-11 py-3 text-sm font-semibold text-primary">Browse connected companies</summary><div className="flex flex-wrap gap-x-4 pb-2">{[...new Set(previewLinks.flatMap(l => [l.from, l.to]))].map(id => <button key={id} className={linkButton} onClick={() => onNode(id)}>{company(id).name}</button>)}</div></details></>}
      </section>
      <div className="grid min-w-0 gap-5">
        <section className={panel}><PanelHeading title="AI risk insights" description="From the mock dependency model" icon={Sparkles} />
          <div className="mx-4 mt-3 mb-4 border-s-2 border-primary bg-depth px-4 py-3 sm:mx-5 sm:mb-5">
            <div className="mb-2 flex flex-wrap items-center gap-2"><Badge tone={alerts.some(a => a.type === 'high') ? 'amber' : 'blue'}>{sufficient ? `${riskLabel} exposure` : 'Coverage limited'}</Badge><span className="text-sm font-medium text-ai">Dependency model v0.1</span></div>
            <h3 className="font-semibold">{sufficient ? `${company(scenario.origin).name} shock exposure` : 'Insufficient data for an insight'}</h3>
            <p className="mt-1 text-sm leading-relaxed text-muted">{sufficient ? <>The selected scenario estimates a <strong className="text-risk">{money(loss)} loss ({percent(lossRate)})</strong> for your portfolio. Your largest sector is {data.sectors[0].name} at {percent(data.sectors[0].weight)}.</> : 'Add at least two holdings with relationship data to get an exposure assessment.'}</p>
            <p className="mt-3 flex items-start gap-2 text-sm text-muted"><Clock3 size={15} className="mt-0.5 shrink-0" /> <span>Updated {snapshotTime(updated)} · Not investment advice</span></p>
            <button className={`${linkButton} mt-1`} onClick={() => onNavigate('assistant')}>Ask about this risk <ArrowRight size={15} /></button>
          </div>
        </section>
        <section className={panel}><PanelHeading title="Risk alerts" description={alerts.length ? `${alerts.length} signals in this snapshot` : 'No alerts in this snapshot'} icon={Bell} />
          <ul className="divide-y divide-line px-4 pt-2 pb-3 sm:px-5">{alerts.map(a => <li key={a.id ?? a.title}><button onClick={() => onNavigate(a.area)} className="flex min-h-11 w-full items-start gap-3 py-3 text-left hover:text-primary"><span className={`mt-0.5 grid size-8 shrink-0 place-items-center rounded-lg ${a.type === 'high' ? 'bg-risk-bg text-risk' : a.type === 'watch' ? 'bg-warn-bg text-warn' : 'bg-depth text-primary'}`}><CircleAlert size={16} /></span><span className="flex-1"><strong className="block text-sm">{a.title}</strong><span className="block text-sm text-muted">{a.detail}</span></span><ArrowRight size={15} className="mt-1 shrink-0 text-muted" /></button></li>)}</ul>
        </section>
      </div>
    </div>

    <section className="pt-1"><div className="mb-3 flex flex-wrap items-center justify-between gap-2"><h2 className="text-[24px] font-semibold tracking-tight">Market pulse</h2><span className="text-sm text-muted">Mock quotes · Updated {snapshotTime(updated)}</span></div>
      <div className="grid items-start gap-5 min-[860px]:max-lg:grid-cols-2 xl:grid-cols-2">
        <section className={panel}><PanelHeading title="Top movers" icon={TrendingUp} />
          <div role="group" aria-label="Top movers category" className="mx-4 mt-2 flex flex-wrap gap-x-3 border-b border-line sm:mx-5">{(['Gainers', 'Losers', 'Most active', 'Volatility'] as const).map(tab => <button key={tab} aria-pressed={moverTab === tab} onClick={() => setMoverTab(tab)} className={`min-h-11 border-b-2 px-1 text-sm font-semibold ${moverTab === tab ? 'border-primary text-primary' : 'border-transparent text-muted'}`}>{tab}</button>)}</div>
          <ul className="divide-y divide-line p-4 pt-1 sm:px-5">{movers.map(c => <li className="flex py-1" key={c.id}>{quote(c.id, moverTab === 'Most active' ? `${plain.format(c.activity)} illustrative volume` : moverTab === 'Volatility' ? `${percent(c.swing)} 7-day range` : undefined)}</li>)}{!movers.length && <li className="py-4 text-sm text-muted">No {moverTab.toLowerCase()} in this snapshot.</li>}</ul>
        </section>
        <section className={panel}><PanelHeading title="Watchlist" description={watchlistName} icon={Bookmark}><button className={linkButton} aria-expanded={adding} onClick={() => setAdding(!adding)}>{adding ? 'Close' : 'Add'}{!adding && <Plus size={15} />}</button></PanelHeading>
          {adding && <form className="mx-4 mt-2 flex flex-wrap gap-2 sm:mx-5" onSubmit={e => { e.preventDefault(); const stock = choices.find(s => watchKey(s) === watchCandidate) ?? choices[0]; if (stock) onWatch(watchKey(stock)); setWatchCandidate(''); setAdding(false) }}>{choices.length ? <><select aria-label="Company to watch" value={watchCandidate || watchKey(choices[0])} onChange={e => setWatchCandidate(e.target.value)} className="min-h-11 min-w-0 flex-1 rounded-lg border border-line bg-surface px-2 text-sm">{choices.map(c => <option value={watchKey(c)} key={c.id}>{c.name}</option>)}</select><button className="min-h-11 rounded-lg bg-button px-3 text-sm font-semibold text-white">Save</button></> : <p className="text-sm text-muted">All loaded securities are already on your watchlist.</p>}</form>}
          <ul className="divide-y divide-line p-4 pt-2 sm:px-5">{watchlist.map(id => {
            const stock = watchQuotes.get(id)
            return <li className="flex items-center gap-1 py-2" key={id}>{stock ? <button className="flex min-h-11 min-w-0 flex-1 items-center justify-between gap-2 text-left hover:text-primary" onClick={() => onCompany(id)}><span className="min-w-0"><strong className="block text-sm">{stock.name}</strong><span className="text-sm text-muted">{stock.symbol}</span></span><span className="hidden w-14 shrink-0 sm:block"><Sparkline values={stock.history.slice(-7).map(p => p.close)} negative={(stock.move ?? 0) < 0} label={`${stock.symbol} trend`} /></span><span className="shrink-0 text-right"><strong className="block text-sm">{stock.price === null ? '—' : money(stock.price)}</strong><span className={`text-sm ${movement(stock.move)}`}>{stock.move === null ? '—' : pct(stock.move)}</span></span></button> : <span className="min-w-0 flex-1 text-sm text-muted wrap-anywhere">{id} · Not in loaded catalog</span>}<button className="grid size-11 shrink-0 place-items-center rounded-md text-primary hover:bg-depth" aria-label={`Remove ${stock?.name ?? id} from watchlist`} onClick={() => { setWatchCandidate(''); onWatch(id) }}><Bookmark size={17} fill="currentColor" /></button></li>
          })}{!watchlist.length && <li className="py-4 text-sm text-muted">Your watchlist is empty. Add a security to start tracking it.</li>}</ul>
          <div className="border-t border-line px-4 sm:px-5"><button className={linkButton} onClick={() => onNavigate('watchlists')}>Manage watchlists <ArrowRight size={15} /></button></div>
        </section>
      </div>
    </section>

    <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1.58fr)_minmax(0,1fr)]">
      <section className={panel}><PanelHeading title="Market news" description="Fictional briefings, not live news" icon={FileText}><button className={linkButton} onClick={() => onNavigate('news')}>All news <ArrowUpRight size={15} /></button></PanelHeading><div className="divide-y divide-line px-4 pt-2 pb-3 sm:px-5">{newsArticles.map(n => <details key={n.id} className="group"><summary className="flex min-h-11 list-none items-center justify-between gap-2 py-3"><span><span className="block text-sm font-semibold text-primary">{n.companyId} · {n.sentiment}</span><strong className="block text-sm font-semibold">{n.headline}</strong><span className="text-sm text-muted">{n.publisher} · {n.hoursAgo}h before snapshot</span></span><ChevronDown size={17} className="shrink-0 text-muted group-open:rotate-180" /></summary><div className="pb-2 text-sm text-muted">{n.summary}<button className={`${linkButton} flex`} onClick={() => onNews(n.id)}>Read event analysis <ArrowRight size={15} /></button></div></details>)}</div></section>
      <section className={panel}><PanelHeading title="Quick actions" icon={GitFork} /><div className="divide-y divide-line p-4 pt-2 sm:px-5">{quick.map(([label, Icon, dest]) => <button key={label} className="flex min-h-11 w-full items-center gap-3 text-left text-sm font-semibold hover:text-primary" onClick={() => onNavigate(dest)}><Icon size={16} className="text-primary" />{label}<ArrowUpRight size={15} className="ml-auto text-muted" /></button>)}</div></section>
    </div>
  </div>
}
