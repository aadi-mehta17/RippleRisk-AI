import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { ArrowLeft, ArrowRight, ArrowUpRight, ChevronDown, Crosshair, GitFork, Maximize, Pause, Play, RotateCcw, Search, SlidersHorizontal, X, Zap } from 'lucide-react'
import { Badge, CardHead, RippleLoading, card, control, figure, iconButton, primary, secondary } from './dashboard-ui'
import ShockPath from './ShockPath'
import { defaultDependencyFilters, dependencyView, evidenceLabels, type DependencyEdge, type DependencyFilters, type EvidenceKind } from './dependency-model'
import { company, defaultScenario, depends, evidenceRecord, holdingValue, money, percent, riskService, shockProfiles, type Holding, type Scenario } from './risk-service'

const Graph = lazy(() => import('./NetworkGraph').catch(() => ({ default: () => <p role="alert" className="p-6 text-sm text-risk">The canvas could not load. Use the company and connection browser below.</p> })))
const evidenceStyles: Record<EvidenceKind, [string, string]> = {
  verified: ['border-primary', 'text-primary'],
  hypothetical: ['border-warn border-dashed', 'text-warn'],
  correlation: ['border-ai border-dotted', 'text-ai'],
}
const evidenceKinds = Object.keys(evidenceLabels) as EvidenceKind[]
const sectors = [...new Set(riskService.companies.map(c => c.sector))].sort()
const ticker = (id: string) => company(id).id
const strength = (edge: DependencyEdge) => edge.kind === 'correlation' ? `r ${edge.coefficient.toFixed(2)}` : percent(edge.weight)
const routeLabel = (edge: DependencyEdge) => `${ticker(edge.from)} ${edge.kind === 'correlation' ? '↔' : '→'} ${ticker(edge.to)}`
const field = 'grid min-w-0 gap-1 text-sm font-semibold text-muted'
export type NetworkSelection = { id: string; kind: 'node' | 'edge' }

function EvidenceLine({ kind }: { kind: EvidenceKind }) {
  return <span className={`inline-flex items-center gap-2 text-sm font-semibold ${evidenceStyles[kind][1]}`}><i aria-hidden="true" className={`w-5 shrink-0 border-t-2 ${evidenceStyles[kind][0]}`} />{evidenceLabels[kind]}</span>
}
function CompanyOptions() {
  return riskService.companies.map(c => <option key={c.id} value={c.id}>{c.name} · {c.id}</option>)
}
function EdgeRow({ edge, selected, onSelect }: { edge: DependencyEdge; selected: boolean; onSelect: () => void }) {
  return <button className="flex min-h-11 w-full items-center justify-between gap-2 rounded-md px-2 py-2 text-left text-sm hover:bg-depth aria-pressed:bg-selected" onClick={onSelect} aria-pressed={selected}>
    <span className="min-w-0"><strong className="block">{routeLabel(edge)}</strong><span className="text-muted">{edge.kind === 'correlation' ? 'Statistical overlay' : `${edge.type} · ${evidenceLabels[edge.kind]}`}</span></span><span className={`shrink-0 font-mono ${evidenceStyles[edge.kind][1]}`}>{strength(edge)}</span>
  </button>
}
function Stat({ label, value, note, warning = false }: { label: string; value: string; note: string; warning?: boolean }) {
  return <div className="min-w-0 px-4 py-3 sm:px-5"><p className="text-sm font-semibold text-muted">{label}</p><p className={`${figure} mt-1.5 text-xl leading-tight font-medium wrap-anywhere sm:text-2xl ${warning ? 'text-risk' : 'text-ink'}`}><span key={value} className="inline-block motion-safe:animate-value-in">{value}</span></p><p className="mt-1 text-sm text-muted">{note}</p></div>
}

export default function DependencyNetwork({ holdings, dark, selection, onSelect, highlighted, latest, inspect, simulate }: {
  holdings: Holding[]; dark: boolean; selection: NetworkSelection; onSelect: (id: string, kind: NetworkSelection['kind']) => void;
  highlighted: string[]; latest?: Scenario; inspect: (id: string) => void; simulate: (scenario: Scenario) => void;
}) {
  const [filters, setFilters] = useState<DependencyFilters>(defaultDependencyFilters)
  const [search, setSearch] = useState('')
  const [locate, setLocate] = useState<{ id: string }>()
  const [settings, setSettings] = useState(false)
  const [labels, setLabels] = useState(true)
  const [scenario, setScenario] = useState<Scenario>(latest ?? defaultScenario)
  const [step, setStep] = useState(-1)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(1100)
  const [fullscreen, setFullscreen] = useState(false)
  const modal = useRef<HTMLDialogElement>(null)
  const expandButton = useRef<HTMLButtonElement>(null)
  const inspector = useRef<HTMLElement>(null)
  const owned = useMemo(() => holdings.map(h => h.id), [holdings])
  const { nodes, edges } = useMemo(() => dependencyView(filters, owned), [filters, owned])
  const graphLinks = useMemo(() => edges.filter(e => e.kind !== 'correlation'), [edges])
  const correlations = useMemo(() => edges.filter(e => e.kind === 'correlation'), [edges])
  const matches = search.trim() ? riskService.companies.filter(c => `${c.name} ${c.id} ${c.sector}`.toLowerCase().includes(search.trim().toLowerCase())) : []
  const selectedEdge = selection.kind === 'edge' ? edges.find(e => e.id === selection.id) : undefined
  const selectedNode = selection.kind === 'node' ? nodes.find(n => n.id === selection.id) : undefined
  const selectedId = selectedEdge?.id ?? selectedNode?.id
  const nearby = selectedNode ? edges.filter(e => e.from === selectedNode.id || e.to === selectedNode.id) : []
  const impacts = useMemo(() => riskService.simulate(scenario), [scenario])
  const last = Math.max(0, ...impacts.map(i => i.step))
  const visible = useMemo(() => impacts.filter(i => i.step <= step), [impacts, step])
  const activeStep = visible.filter(i => i.step === step)
  const visibleInMap = visible.filter(i => nodes.some(n => n.id === i.id)).length
  const portfolioLoss = visible.reduce((total, impact) => total + holdings.filter(h => h.id === impact.id).reduce((value, h) => value + holdingValue(h), 0) * impact.stress, 0)
  const selectedImpact = selectedNode && visible.find(i => i.id === selectedNode.id)
  const filtersChanged = filters !== defaultDependencyFilters || !labels
  const graphHighlights = useMemo(() => [...highlighted, ...(selectedEdge ? [selectedEdge.from, selectedEdge.to] : [])], [highlighted, selectedEdge])
  const currentStage = step < 0 ? 'Ready to replay' : step === 0 ? 'Direct impact' : `Propagation · hop ${step}`
  useEffect(() => {
    if (!playing) return
    const timer = window.setTimeout(() => {
      if (step >= last) setPlaying(false)
      else setStep(step + 1)
    }, speed)
    return () => window.clearTimeout(timer)
  }, [playing, last, step, speed])
  useEffect(() => { if (fullscreen && !modal.current?.open) modal.current?.showModal() }, [fullscreen])
  function patch<K extends keyof DependencyFilters>(key: K, value: DependencyFilters[K]) { setFilters(f => ({ ...f, [key]: value })) }
  function changeScenario(next: Scenario) { setScenario(next); setStep(-1); setPlaying(false) }
  function showCompany(id: string) {
    if (!nodes.some(n => n.id === id)) setFilters(defaultDependencyFilters)
    setSearch('')
    onSelect(id, 'node')
    if (nodes.some(n => n.id === id)) setLocate({ id })
  }
  function stepTo(next: number) { setPlaying(false); setStep(next) }
  function play() {
    if (playing) { setPlaying(false); return }
    if (step < 0 || step >= last) setStep(0)
    setPlaying(true)
  }
  function replayFrom(id: string) {
    setScenario({ ...scenario, origin: id })
    setStep(0)
    setPlaying(true)
  }
  function leave(action: () => void) { modal.current?.close(); action() }

  const renderDesk = (expanded = false) => <div className="grid min-w-0 gap-4">
    <section className={`${card} grid grid-cols-2 divide-line sm:grid-cols-4 sm:divide-x`} aria-label="Network snapshot">
      <Stat label="Companies" value={`${nodes.length} / ${riskService.companies.length}`} note="Visible in map" />
      <Stat label="Connections" value={String(edges.length)} note={`${graphLinks.length} dependencies · ${correlations.length} correlations`} />
      <Stat label="Reached by shock" value={step < 0 ? '—' : String(visible.length)} note={step < 0 ? 'Play to trace impacts' : `${visibleInMap} visible · ${activeStep.length} at this step`} />
      <Stat label="Estimated portfolio loss" value={step < 0 ? '—' : money(portfolioLoss)} note="Hypothetical · through this step" warning={portfolioLoss > 0} />
    </section>

    <div className="grid min-w-0 items-start gap-4 xl:grid-cols-[minmax(0,2.3fr)_minmax(18rem,1fr)]">
      <section className={card} aria-label="Dependency graph workbench">
        <div className="flex flex-wrap items-center gap-2 p-3 sm:px-4">
          <form className="relative min-w-0 flex-[1_1_12rem]" onSubmit={e => { e.preventDefault(); if (matches[0]) showCompany(matches[0].id) }}>
            <label className={`${control} flex items-center gap-2`}><Search aria-hidden="true" size={17} className="shrink-0 text-muted" /><input type="search" aria-label="Find a company in the network" placeholder="Find company, ticker or sector" className="min-w-0 flex-1 bg-transparent placeholder:text-muted" value={search} onChange={e => setSearch(e.target.value)} onKeyDown={e => { if (e.key === 'Escape' && search) { e.stopPropagation(); e.preventDefault(); setSearch('') } }} /></label>
            {search.trim() && <div className="absolute inset-x-0 top-full z-10 mt-1 max-h-64 overflow-auto rounded-md border border-control-line bg-surface p-1 shadow-lg">
              {matches.length ? matches.map(c => <button type="button" key={c.id} className="flex min-h-11 w-full items-center justify-between gap-2 rounded px-2 text-left text-sm hover:bg-depth" onClick={() => showCompany(c.id)}><span>{c.name}<span className="block text-muted">{c.sector}</span></span><span className="font-mono text-primary">{c.id}</span></button>) : <p className="p-3 text-sm text-muted" role="status">No matching companies.</p>}
            </div>}
          </form>
          <button className={secondary} aria-expanded={settings} onClick={() => setSettings(v => !v)}><SlidersHorizontal size={16} /> Filters{filtersChanged && <span aria-label="Filters active" className="size-2 rounded-full bg-primary" />}</button>
          {expanded ? <button autoFocus className={secondary} onClick={() => modal.current?.close()}><X size={17} /> Exit fullscreen</button> : <button ref={expandButton} className={iconButton} aria-label="Fullscreen network" title="Fullscreen network" aria-haspopup="dialog" onClick={() => setFullscreen(true)}><Maximize size={17} /></button>}
        </div>
        {settings && <div className="grid gap-3 border-t border-line bg-depth p-4 sm:grid-cols-2">
          <label className={field}>Focus company<select className={control} value={filters.focus} onChange={e => { setFilters(f => ({ ...f, focus: e.target.value, depth: f.depth === 'all' ? '1' : f.depth })); onSelect(e.target.value, 'node') }}><CompanyOptions /></select></label>
          <label className={field}>Hop limit<select className={control} value={filters.depth} onChange={e => patch('depth', e.target.value)}><option value="all">No hop limit</option>{[1,2,3,4].map(n => <option key={n} value={n}>{n} {n === 1 ? 'connection' : 'connections'} from focus</option>)}</select></label>
          <label className={field}>Direction from focus<select className={control} value={filters.direction} onChange={e => patch('direction', e.target.value as DependencyFilters['direction'])}><option>Both</option><option>Upstream</option><option>Downstream</option></select></label>
          <label className={field}>Relationship type<select className={control} value={filters.type} onChange={e => patch('type', e.target.value as DependencyFilters['type'])}><option>All types</option>{['Supply','Credit','Customer'].map(t => <option key={t}>{t}</option>)}</select></label>
          <label className={field}>Sector<select className={control} value={filters.sector} onChange={e => patch('sector', e.target.value)}><option>All sectors</option>{sectors.map(s => <option key={s}>{s}</option>)}</select></label>
          <label className={field}>Minimum dependency strength: {filters.minimum}%<input className="min-h-11 w-full accent-primary" type="range" min={0} max={50} step={1} value={filters.minimum} onChange={e => patch('minimum', +e.target.value)} /></label>
          <div className="flex flex-wrap gap-x-4 gap-y-1 sm:col-span-2">
            <label className="flex min-h-11 cursor-pointer items-center gap-2 text-sm"><input type="checkbox" checked={filters.holdingsOnly} onChange={e => patch('holdingsOnly', e.target.checked)} /> Near holdings</label>
            <label className="flex min-h-11 cursor-pointer items-center gap-2 text-sm"><input type="checkbox" checked={labels} onChange={e => setLabels(e.target.checked)} /> Company labels</label>
            <button className={`${secondary} sm:ml-auto`} onClick={() => { setFilters(defaultDependencyFilters); setLabels(true); setSearch('') }}>Reset filters</button>
          </div>
        </div>}
        <div className="flex flex-wrap items-center gap-1.5 border-t border-line px-3 py-2 sm:px-4" role="group" aria-label="Evidence layers">
          {evidenceKinds.map(kind => <button key={kind} className="inline-flex min-h-11 items-center rounded-md border border-line px-2.5 aria-pressed:border-control-line aria-pressed:bg-depth hover:bg-depth" aria-pressed={filters.kinds.includes(kind)} onClick={() => patch('kinds', filters.kinds.includes(kind) ? filters.kinds.filter(k => k !== kind) : [...filters.kinds, kind])}><EvidenceLine kind={kind} /></button>)}
          <button className="ml-auto inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-primary xl:hidden" onClick={() => inspector.current?.focus()}><Crosshair size={15} /> Inspector</button>
        </div>
        <Suspense fallback={<RippleLoading>Loading the network…</RippleLoading>}>
          <Graph nodes={nodes} links={graphLinks} correlations={correlations} owned={owned} selected={selectedId} locate={locate} impacts={visible} highlighted={graphHighlights} dark={dark} spread playing={playing} speedMs={speed} signature expanded={expanded} labels={labels} onSelect={onSelect} />
        </Suspense>
        <div className="border-t border-line bg-depth/60 p-3 sm:px-4" aria-label="Shock replay controls">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="min-w-0"><h3 className="flex items-center gap-2 text-sm font-semibold"><Zap size={15} className="shrink-0 text-warn" /> Shock replay</h3><p role="status" className="mt-0.5 text-sm text-muted">{currentStage} · {scenario.origin} · {activeStep.length} reached{visible.length > visibleInMap ? ' · Some impacts hidden' : ''}</p></div>
            <div className="flex flex-wrap items-center gap-1.5">
              <button className={iconButton} aria-label="Previous replay step" disabled={step < 0} onClick={() => stepTo(step - 1)}><ArrowLeft size={17} /></button>
              <button className={primary} onClick={play}>{playing ? <Pause size={16} /> : <Play size={16} />}{playing ? 'Pause' : step >= last ? 'Replay shock' : 'Play shock'}</button>
              <button className={iconButton} aria-label="Next replay step" disabled={step >= last} onClick={() => stepTo(step + 1)}><ArrowRight size={17} /></button>
              <button className={iconButton} aria-label="Reset playback" onClick={() => stepTo(-1)}><RotateCcw size={17} /></button>
            </div>
          </div>
          <input aria-label="Replay timeline" aria-valuetext={currentStage} type="range" min={-1} max={last} step={1} value={step} onChange={e => stepTo(+e.target.value)} className="block min-h-11 w-full accent-primary" />
        </div>
        <p className="border-t border-line px-4 py-3 text-sm leading-relaxed text-muted"><strong className="text-ink">Read the map:</strong> Arrows show where stress can travel, thicker arrows mean stronger dependencies, and double rings mark your holdings. Amber rings show propagated stress. Dotted correlations never carry stress.</p>
        <details className="group border-t border-line px-4">
          <summary className="flex min-h-11 list-none items-center justify-between gap-2 text-sm font-semibold">Browse companies and connections <ChevronDown size={17} className="text-muted group-open:rotate-180" /></summary>
          <div className="grid gap-3 pb-4 sm:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]"><div><h3 className="text-sm font-semibold text-muted">Companies</h3>{nodes.map(n => <button key={n.id} className="flex min-h-11 w-full items-center justify-between rounded-md px-2 text-left text-sm hover:bg-depth aria-pressed:bg-selected" aria-pressed={selectedNode?.id === n.id} onClick={() => onSelect(n.id, 'node')}>{n.name}<span className="font-mono text-muted">{n.id}</span></button>)}</div>
          <div><h3 className="text-sm font-semibold text-muted">Connections</h3>{edges.map(e => <EdgeRow key={e.id} edge={e} selected={selectedEdge?.id === e.id} onSelect={() => onSelect(e.id, 'edge')} />)}{!edges.length && <p className="py-2 text-sm text-muted">No connections match these filters.</p>}</div></div>
        </details>
      </section>

      <aside ref={inspector} tabIndex={-1} aria-label="Network inspector" className={`${card} scroll-mt-32`}>
        <div className="flex items-center gap-2 border-b border-line px-4 py-3 text-sm font-semibold sm:px-5"><Crosshair size={16} className="text-primary" /> Network inspector</div>
        {selectedEdge ? <div className="grid gap-3 p-4 sm:p-5">
          <EvidenceLine kind={selectedEdge.kind} />
          <h2 className="text-xl leading-tight font-semibold tracking-tight">{selectedEdge.kind === 'correlation' ? `${company(selectedEdge.from).name} and ${company(selectedEdge.to).name}` : depends(selectedEdge)}</h2>
          <div className="rounded-md border border-line bg-depth p-3"><p className="text-sm text-muted">{selectedEdge.kind === 'correlation' ? 'Pearson return correlation' : `${selectedEdge.type} dependency strength`}</p><p className={`${figure} mt-1 text-2xl font-medium`}>{strength(selectedEdge)}</p><p className="mt-1 text-sm text-muted">{selectedEdge.kind === 'correlation' ? 'Values range from −1 to +1.' : `Stress direction: ${routeLabel(selectedEdge)}`}</p></div>
          {selectedEdge.kind === 'correlation' ? <p className="text-sm leading-relaxed text-muted">Based on 29 daily returns from 30 synthetic observations. Co-movement is not evidence of a business relationship and is excluded from shock calculations.</p> : <>
            <p className="text-sm leading-relaxed text-muted">{evidenceRecord(selectedEdge).claim}</p>
            <dl className="grid gap-2 border-t border-line pt-3 text-sm"><div><dt className="font-semibold">Evidence record</dt><dd className="text-muted">{evidenceRecord(selectedEdge).source} · {evidenceRecord(selectedEdge).year}</dd></div><div><dt className="font-semibold">Interpretation</dt><dd className="text-muted">{selectedEdge.verified ? 'Supported within the fictional dataset only.' : 'Unverified dependency assumption used by the demo model.'}</dd></div></dl>
          </>}
          <div className="flex flex-wrap gap-2"><button className={secondary} onClick={() => showCompany(selectedEdge.from)}><ArrowLeft size={15} /> {selectedEdge.from}</button><button className={secondary} onClick={() => showCompany(selectedEdge.to)}>{selectedEdge.to} <ArrowRight size={15} /></button></div>
        </div> : selectedNode ? <div className="grid gap-4 p-4 sm:p-5">
          <div><div className="mb-2 flex flex-wrap items-center gap-2"><Badge>{selectedNode.exchange}: {selectedNode.id}</Badge>{owned.includes(selectedNode.id) && <Badge>Your holding</Badge>}</div><h2 className="text-2xl leading-tight font-semibold tracking-tight">{selectedNode.name}</h2><p className="mt-1 text-sm text-muted">{selectedNode.sector} · Fictional listing</p></div>
          <div className="rounded-md border border-line bg-depth p-3"><p className="text-sm font-medium text-muted">Modelled price impact</p><p className={`${figure} mt-1 text-xl font-medium ${selectedImpact ? 'text-risk' : ''}`}>{selectedImpact ? `−${percent(selectedImpact.stress)}` : '—'}</p><p className="mt-1 text-sm text-muted">{selectedImpact ? selectedImpact.step === 0 ? 'Direct impact' : `Reached at hop ${selectedImpact.step}` : step < 0 ? 'Play a shock to see estimated impact.' : 'Not reached at this step.'}</p></div>
          {selectedImpact && <ShockPath key={selectedNode.id} impacts={visible} id={selectedNode.id} origin={scenario.origin} />}
          <div><h3 className="mb-1 text-sm font-semibold">Visible connections · {nearby.length}</h3><div className="max-h-[17rem] overflow-y-auto">{nearby.map(e => <EdgeRow key={e.id} edge={e} selected={false} onSelect={() => onSelect(e.id, 'edge')} />)}{!nearby.length && <p className="text-sm text-muted">No connections in the current view.</p>}</div></div>
          <div className="grid gap-2"><button className={primary} onClick={() => replayFrom(selectedNode.id)}><Zap size={16} /> Replay from this company</button><button className={secondary} onClick={() => { setFilters(f => ({ ...f, focus: selectedNode.id, depth: '1', direction: 'Both' })); setSettings(true) }}><GitFork size={16} /> Explore one hop</button><button className={secondary} onClick={() => leave(() => inspect(selectedNode.id))}>Open stock research <ArrowUpRight size={16} /></button></div>
        </div> : <div className="p-5"><h2 className="font-semibold">Select a company or connection</h2><p className="mt-1 text-sm text-muted">Use search, pick a node on the map, or browse the list. If your selection is filtered out, reset the view to reveal it.</p>{filtersChanged && <button className={`${secondary} mt-3`} onClick={() => setFilters(defaultDependencyFilters)}>Reset filters</button>}</div>}
      </aside>
    </div>

    <section className={card} aria-label="Shock propagation replay">
      <CardHead title="Replay scenario settings" subtitle="Set up a hypothetical disruption. Filters hide map elements but do not change the simulation."><Badge tone="amber">Illustrative scenario</Badge></CardHead>
      <div className="grid gap-3 border-t border-line bg-depth p-4 lg:grid-cols-4">
        <label className={field}>Shock origin<select className={control} value={scenario.origin} onChange={e => changeScenario({ ...scenario, origin: e.target.value })}><CompanyOptions /></select></label>
        <label className={field}>Shock type<select className={control} value={scenario.type} onChange={e => changeScenario({ ...scenario, type: e.target.value as Scenario['type'] })}>{Object.keys(shockProfiles).map(t => <option key={t}>{t}</option>)}</select></label>
        <label className={field}>Intensity: {scenario.severity}%<input className="min-h-11 w-full accent-primary" type="range" min={5} max={90} step={5} value={scenario.severity} onChange={e => changeScenario({ ...scenario, severity: +e.target.value })} /></label>
        <label className={field}>Playback speed<select className={control} value={speed} onChange={e => setSpeed(+e.target.value)}><option value={1700}>Slow</option><option value={1100}>Normal</option><option value={650}>Fast</option></select></label>
      </div>
      <div className="flex flex-wrap items-center gap-2 border-y border-line p-4">
        {latest && <button className={secondary} onClick={() => changeScenario(latest)}>Load latest simulator run</button>}
        <button className={`${secondary} sm:ml-auto`} onClick={() => leave(() => simulate(scenario))}>Open full simulator <ArrowUpRight size={15} /></button>
      </div>
      <div className="p-4">
        <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1"><h3 className="font-semibold">{currentStage}</h3><p className="text-sm text-muted">{company(scenario.origin).name} · {scenario.duration} days · up to {scenario.depth} hops</p></div>
        <div className="mt-3 flex flex-wrap gap-2" aria-label="Companies reached in this step">{activeStep.map(i => <button key={i.id} className={secondary} onClick={() => showCompany(i.id)}>{company(i.id).name} <span className="font-semibold text-risk">−{percent(i.stress)}</span></button>)}</div>
        {step < 0 && <p className="text-sm text-muted">Use the replay controls below the map to inspect a step.</p>}
      </div>
    </section>
  </div>

  return <>{!fullscreen && renderDesk()}<dialog ref={modal} aria-label="Fullscreen company dependency network" onClose={() => { setFullscreen(false); requestAnimationFrame(() => expandButton.current?.focus()) }} className="fixed inset-0 m-0 h-dvh max-h-none w-screen max-w-none overflow-y-auto bg-page p-0 text-ink">{fullscreen && <div className="mx-auto max-w-[1680px] p-3 sm:p-6">{renderDesk(true)}</div>}</dialog></>
}
