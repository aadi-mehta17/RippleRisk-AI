import { lazy, Suspense, useEffect, useLayoutEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { Activity, ArrowDownRight, ArrowLeft, ArrowRight, ArrowUpRight, BriefcaseBusiness, ChartNoAxesCombined, ChevronDown, CircleHelp, Clock3, Download, Moon, Network, Pause, Play, Plus, RotateCcw, Send, ShieldAlert, Sparkles, Sun, X, Zap } from 'lucide-react'
import Workspace, { pageFromHash, pageHash, type Page } from './Workspace'
import Dashboard, { snapshotTime, type RiskAlert } from './Dashboard'
import RiskChart from './RiskChart'
import { ForecastView, MonteCarloView, PortfolioAnalysisView, WatchlistView } from './ResearchViews'
import { initialPortfolios, initialWatchlists, sampleHoldingInput, samplePredictionId } from './demo-workspace'
import { Badge, CardHead, Metric, RippleLoading, button, card, control, eyebrowStyle, figure, iconButton, pageTitle, primary, secondary } from './dashboard-ui'
import ShockPath from './ShockPath'
import { readPortfolioCsv, sampleCost } from './portfolio-models'
import { company, defaultScenario, depends, evidence, holdingValue, industrialPortfolio, mockPortfolio, money, percent, riskService, scenarioResults, shockProfiles, type Holding, type Scenario, type ShockType } from './risk-service'
import DependencyNetwork from './DependencyNetwork'
import WorkspaceSettings, { alertId, reportFormats, settingsPages, type ReportFormat, type SettingsPage } from './WorkspaceSettings'
import type { ReportSheet } from './report-export'
import EntryFlow, { entryRoutes, isEntryRoute, type DemoIdentity, type EntryRoute, type PortfolioSetup } from './EntryFlow'
import { exportCsv, StockExplorer, StockScreener, type SavedScreen, type TableActions } from './MarketDirectory'
import { MarketNews, StockDetails } from './MarketResearch'
import { demoStocks, thresholdMet, watchKey, type Stock } from './market-service'

import { equity, request, useData, type Snapshot } from './local'
import { Details as ExchangeDetails, Filings, Overview as ExchangeOverview, Screen as ExchangeScreen } from './Markets'
import type { Exchange, Watchlist } from './contracts'
import { ExchangePortfolio, quoteHoldings } from './ExchangePortfolio'
import { DataReview, ProviderQuotes } from './ProviderTools'
import { Network as DisclosedNetwork, Research as ExchangeResearch, Workbench } from './Research'

type Account = { id: string; email: string }
type SavedWorkspace = {
  revision: number
  profile: string
  dark: boolean
  format: ReportFormat
  enabledAlerts: { high: boolean; watch: boolean; info: boolean }
  portfolios: typeof initialPortfolios
  watchlists: Watchlist[]
}

async function loadWorkspace(account: Account, signal?: AbortSignal) {
  const record = await request<{ owner: string; state: SavedWorkspace | null }>('auth/workspace', undefined, 'GET', signal)
  if (record.owner !== account.id) throw new Error('The signed-in account changed. Reload to continue.')
  return record.state
}

const NetworkGraph = lazy(() => import('./NetworkGraph').catch(() => ({ default: () => <p role="alert" className="p-5 text-sm text-risk">The graph could not load. You can still browse the companies and relationships below.</p> })))
const headings: Record<Exclude<Page, SettingsPage>, [string, string, string]> = {
  Dashboard: ['Market intelligence / India', 'Market overview', 'Your holdings, market moves and the risks connecting them.'],
  Settings: ['WORKSPACE SETTINGS', 'Settings', 'Manage your demo workspace and find documentation.'],
  'My Portfolio': ['INVESTMENTS', 'My Portfolio', 'Manage multiple portfolios, import holdings and keep track of your cost basis.'],
  'Portfolio Analysis': ['PORTFOLIO INTELLIGENCE', 'Portfolio Analysis', 'Track growth, allocation and risk across your active portfolio.'],
  'AI Risk Predictor': ['COMPANY INTELLIGENCE', 'AI Risk Predictor', 'Explore the inputs behind an illustrative risk score and see where verified predictions are unavailable.'],
  'Monte Carlo': ['PROBABILITY LAB', 'Monte Carlo', 'Explore a range of future portfolio values and quantify downside risk.'],
  Watchlists: ['MARKET MONITOR', 'Watchlists', 'Follow companies, compare price performance and set price thresholds.'],
  Companies: ['MARKET INTELLIGENCE', 'Stock Explorer', 'Search NSE and BSE securities, compare prices, and check what data is available.'],
  'Stock Details': ['MARKET INTELLIGENCE / STOCK EXPLORER', 'Stock research', 'Review recorded prices, sector classification and exchange filings.'],
  'Stock Screener': ['MARKET INTELLIGENCE', 'Stock Screener', 'Filter saved exchange closes by price, trading volume, sector or industry.'],
  'Sector Heatmap': ['MARKET INTELLIGENCE', 'Sector Heatmap', 'Compare median price moves by sector over 1, 5 or 20 trading sessions.'],
  'Market News': ['MARKET INTELLIGENCE', 'Market News', 'Browse saved company announcements from NSE and BSE.'],
  'Data Coverage': ['RESEARCH / DATA QUALITY', 'Data Sources & Coverage', 'See what is loaded, what is missing, and how the historical project snapshot differs.'],
  Network: ['RIPPLERISK AI / RELATIONSHIP INTELLIGENCE', 'Company Dependency Network', 'See who depends on whom, inspect the evidence, and trace how a shock could reach your portfolio.'],
  Simulator: ['SCENARIO WORKBENCH', 'Shock Simulator', 'Start a shock and follow its impact on your portfolio, one connection at a time.'],
  Analytics: ['RISK MODELLING', 'Risk Analytics', 'Explore a range of possible portfolio losses under the selected shock.'],
  Reports: ['PORTFOLIO DOCUMENTS', 'Risk Reports', 'Preview and export an estimate of your portfolio exposure.'],
  'Model Performance': ['AI INTELLIGENCE / EVALUATION', 'Model Performance', 'Compare example model versions and see how risk scores are evaluated.'],
}
type Citation = { label: string; page: Page; edge?: string }
type Turn = { question: string; text: string; sources: Citation[]; ids?: string[] }
const prompts = ['Which holding is most exposed?', 'How is model performance evaluated?', 'Where does the data come from?']
const shocks = Object.keys(shockProfiles) as ShockType[]
const emptyHoldings: Holding[] = []
const portfolioLabels = { current: 'Current portfolio', industrial: 'Industrial sample' }
type PortfolioChoice = keyof typeof portfolioLabels
type RunSnapshot = { scenario: Scenario; holdings: Holding[]; portfolio: PortfolioChoice }
type ReportExport = { id: string; name: string; format: ReportFormat; date: Date; sheets: ReportSheet[] }
type Route = Page | EntryRoute
type ProspectiveStatus = {
  counts: { observations: number; forecasts: number; results: number }
  discovery: { filing_discovery: number; disruption_events: number; event_forecasts: number }
}
function stockFromHash() { try { return window.location.hash.startsWith('#stock/') ? decodeURIComponent(window.location.hash.slice(7)) : '' } catch { return '' } }
function newsFromHash() { try { return window.location.hash.startsWith('#news/') ? decodeURIComponent(window.location.hash.slice(6)) : '' } catch { return '' } }
function routeFromHash(): Route {
  const { hash } = window.location
  return entryRoutes.find(route => pageHash(route) === hash.split('?')[0]) ?? (hash ? pageFromHash() : 'Dashboard')
}
function Legend({ simulator = false }: { simulator?: boolean }) {
  return <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-line px-4 py-3 text-sm text-muted sm:px-5">
    <span className="inline-flex items-center gap-2"><i className="size-3.5 rounded-full border-[3px] border-double border-primary" /> Your holding</span>
    <span className="inline-flex items-center gap-2"><i className="size-3.5 rounded-full border border-primary bg-depth" /> Connected company</span>
    <span className="inline-flex items-center gap-2"><ArrowRight size={15} /> {simulator ? 'Shock spread' : 'Shock direction'}</span>
    {simulator && <span className="inline-flex items-center gap-2 text-warn"><i className="size-3.5 rounded-full border border-warn bg-warn-bg" /> Affected</span>}
  </div>
}
function CompanyOptions() {
  return <>{riskService.companies.map(c => <option key={c.id} value={c.id}>{c.name} ({c.id})</option>)}</>
}

export default function App() {
  const [requestedRoute, setRequestedRoute] = useState<Route>(routeFromHash)
  const [identity, setIdentity] = useState<DemoIdentity | null>(null)
  const [account, setAccount] = useState<Account | null>(null)
  const signedIn = account !== null
  const { data: providerStatus } = useData<{ quotes: boolean; local_model: boolean }>(account ? 'provider/status' : '')
  const { data: prospectiveStatus } = useData<ProspectiveStatus>('research/prospective-suppliers')
  const { data: graphStudy } = useData<{rows: number; events: number; metrics: Record<string, {brier: number; average_precision: number}>}>("models/graph-learning")
  const [modelBusy, setModelBusy] = useState(false)
  const [checkingAccount, setCheckingAccount] = useState(true)
  const [revision, setRevision] = useState(0)
  const [savedContent, setSavedContent] = useState('')
  const [accountBusy, setAccountBusy] = useState(false)
  const [accountNotice, setAccountNotice] = useState('')
  const [onboarded, setOnboarded] = useState(false)
  const [setupNotice, setSetupNotice] = useState('')
  const route = isEntryRoute(requestedRoute)
    ? requestedRoute === 'Onboarding' ? !signedIn ? 'Login' : onboarded ? 'Dashboard' : 'Onboarding' : requestedRoute
    : !signedIn ? 'Login' : onboarded ? requestedRoute : 'Onboarding'
  const entryRoute = isEntryRoute(route) ? route : null
  const page: Page = isEntryRoute(route) ? 'Dashboard' : route
  const [dark, setDark] = useState(false)
  const [profile, setProfile] = useState('Demo investor')
  const [format, setFormat] = useState<ReportFormat>('PDF')
  const [enabledAlerts, setEnabledAlerts] = useState({ high: true, watch: true, info: true })
  const [seen, setSeen] = useState<string[]>([])
  const [exportStatus, setExportStatus] = useState('')
  const [exporting, setExporting] = useState(false)
  const [exports, setExports] = useState<ReportExport[]>([])
  const [updated, setUpdated] = useState(() => new Date())
  const [refreshing, setRefreshing] = useState(false)
  const [refreshError, setRefreshError] = useState('')
  const [watchlists, setWatchlists] = useState(initialWatchlists)
  const dashboardWatchlist = watchlists[0]
  const refreshAbort = useRef<AbortController | null>(null)
  useEffect(() => () => refreshAbort.current?.abort(), [])
  const [portfolios, setPortfolios] = useState(initialPortfolios)
  const [portfolioId, setPortfolioId] = useState('core')
  const workspaceContent = { profile, dark, format, enabledAlerts, portfolios, watchlists }
  const workspaceDirty = !!account && JSON.stringify(workspaceContent) !== savedContent

  useEffect(() => {
    if (accountNotice !== 'Workspace saved.') return
    if (workspaceDirty) {
      setAccountNotice('')
      return
    }
    const timer = window.setTimeout(() => setAccountNotice(''), 2500)
    return () => window.clearTimeout(timer)
  }, [accountNotice, workspaceDirty])


  function openAccount(next: Account, saved: SavedWorkspace | null, name?: string) {
    const nextProfile = saved?.profile ?? name ?? next.email.split('@')[0].slice(0, 40)
    const nextPortfolios = saved?.portfolios ?? [{ id: 'core', name: 'My portfolio', holdings: [], market: 'exchange' as const }]
    const nextWatchlists = saved?.watchlists?.length ? saved.watchlists : [{ id: 'market', name: 'My watchlist', symbols: [], alerts: {} }]
    const preferences = { dark: saved?.dark ?? false, format: saved?.format ?? 'PDF' as const,
      enabledAlerts: saved?.enabledAlerts ?? { high: true, watch: true, info: true } }
    setIdentity({ email: next.email, name: nextProfile })
    setProfile(nextProfile)
    setDark(preferences.dark)
    setFormat(preferences.format)
    setEnabledAlerts(preferences.enabledAlerts)
    setPortfolios(nextPortfolios)
    setPortfolioId(nextPortfolios[0].id)
    setWatchlists(nextWatchlists)
    setRevision(saved?.revision ?? 0)
    setSavedContent(saved ? JSON.stringify({ profile: nextProfile, ...preferences, portfolios: nextPortfolios, watchlists: nextWatchlists }) : '')
    setAccount(next)
    setOnboarded(true)
  }

  useEffect(() => {
    const abort = new AbortController()
    async function resume() {
      try {
        const next = await request<Account>('auth/me', undefined, 'GET', abort.signal)
        const saved = await loadWorkspace(next, abort.signal)
        if (!abort.signal.aborted) openAccount(next, saved)
      } catch {
        // Without a valid session, workspace routes require sign-in.
      } finally {
        if (!abort.signal.aborted) setCheckingAccount(false)
      }
    }
    void resume()
    return () => abort.abort()
  }, [])

  useEffect(() => {
    if (!workspaceDirty) return
    const warn = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = '' }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [workspaceDirty])
  const activePortfolio = portfolios.find(p => p.id === portfolioId) ?? portfolios[0]
  const exchangePortfolio = activePortfolio.market === 'exchange'
    || (activePortfolio.market !== 'demo' && !!account && !activePortfolio.holdings.length)
  const holdings = exchangePortfolio ? emptyHoldings : activePortfolio.holdings
  const [exchangeSelection, setExchangeSelection] = useState('')
  const [exchangeEditor, setExchangeEditor] = useState(0)
  const [portfolioName, setPortfolioName] = useState('')
  const [draftHolding, setDraftHolding] = useState(sampleHoldingInput)
  const [editingHolding, setEditingHolding] = useState<string | null>(null)
  const [confirmRemoval, setConfirmRemoval] = useState(false)
  const [pendingHolding, setPendingHolding] = useState('')
  const [pendingImport, setPendingImport] = useState<{ portfolio: string; name: string; rows: Holding[] } | null>(null)
  const [importBusy, setImportBusy] = useState(false)
  const [importError, setImportError] = useState('')
  const importSequence = useRef(0)
  const portfolioSummary = useMemo(() => riskService.overview(holdings, updated), [holdings, updated])
  const [notice, setNotice] = useState('')
  const [stockId, setStockId] = useState(stockFromHash)
  const [newsId, setNewsId] = useState(newsFromHash)
  const [predictionId, setPredictionId] = useState(samplePredictionId)
  const [compare, setCompare] = useState<string[]>([])
  const [savedScreens, setSavedScreens] = useState<SavedScreen[]>([])
  const [catalog, setCatalog] = useState<Snapshot | null>(null)
  const [catalogError, setCatalogError] = useState('')
  const [catalogAttempt, setCatalogAttempt] = useState(0)
  const [marketNotice, setMarketNotice] = useState('')
  const [shareStatus, setShareStatus] = useState<{ shared: boolean; status: string; checked_at?: string; last_success?: string; steps?: Record<string,string> }>()
  const catalogRevision = useRef<string | undefined>(undefined)
  const sharedCommit = useRef<string | undefined>(undefined)
  const [detailVenue, setDetailVenue] = useState<Exchange | null>(null)
  const demoCatalog = useMemo(() => demoStocks(updated), [updated])
  const stocks = useMemo(() => catalog?.items.map(stock => equity(stock)) ?? [], [catalog])
  const stocksById = useMemo(() => new Map(stocks.map(stock => [stock.id, stock])), [stocks])
  const exchangeValue = exchangePortfolio ? quoteHoldings(activePortfolio.holdings, stocksById) : null
  const watchUniverse = useMemo(() => [...stocks, ...demoCatalog], [stocks, demoCatalog])
  const watchedSecurities = useMemo(() => new Map(watchUniverse.map(s => [watchKey(s), s])), [watchUniverse])
  const exchangeStock = stocks.find(s => s.id === stockId)
  const activeStock = exchangeStock ?? demoCatalog.find(s => s.id === stockId)
  useEffect(() => {
    if (!signedIn) return
    const abort = new AbortController()
    setCatalogError('')
    request<Snapshot>('workspace', undefined, 'GET', abort.signal)
      .then(data => {
        if (!data.coverage || !Array.isArray(data.items) || data.items.length !== data.coverage.active) {
          throw new Error('The exchange catalog is incomplete.')
        }
        if (!abort.signal.aborted) {
          setCatalog(data)
          if (catalogAttempt > 0) setMarketNotice(`Saved prices refreshed through ${data.coverage.end}. Your workspace changes are retained.`)
        }
      })
      .catch(error => { if (!abort.signal.aborted) setCatalogError(error instanceof Error ? error.message : 'Unable to load the exchange catalog.') })
    return () => abort.abort()
  }, [signedIn, catalogAttempt])
  useEffect(() => {
    if (catalogRevision.current && catalog?.revision && catalogRevision.current !== catalog.revision) {
      setMarketNotice('Saved market data updated. Your workspace changes are retained.')
      window.dispatchEvent(new Event('rr:market-updated'))
    }
    catalogRevision.current = catalog?.revision
  }, [catalog?.revision])
  useEffect(() => {
    if (!signedIn) return
    const abort = new AbortController()
    let busy = false
    async function check() {
      if (busy || document.visibilityState === 'hidden') return
      busy = true
      try {
        const results = await Promise.allSettled([
          request<{ revision: string; reload_required: boolean }>('health', undefined, 'GET', abort.signal),
          request<{ shared: boolean; status: string; checked_at?: string; last_success?: string; commit?: string; steps?: Record<string,string> }>('sharing/status', undefined, 'GET', abort.signal),
        ])
        if (abort.signal.aborted) return
        const [health, sharing] = results
        if (sharing.status === 'fulfilled') {
          setShareStatus(sharing.value)
          if (sharedCommit.current && sharing.value.commit && sharedCommit.current !== sharing.value.commit) window.dispatchEvent(new Event('rr:market-updated'))
          sharedCommit.current = sharing.value.commit
        }
        if (health.status === 'fulfilled' && catalog?.revision && health.value.revision !== catalog.revision && !health.value.reload_required) setCatalogAttempt(value => value + 1)
        if (health.status === 'rejected') setMarketNotice('The market-data check failed. Showing the last loaded snapshot; retry with Refresh saved prices.')
      } finally { busy = false }
    }
    void check()
    const timer = window.setInterval(check, 60_000)
    document.addEventListener('visibilitychange', check)
    return () => { abort.abort(); window.clearInterval(timer); document.removeEventListener('visibilitychange', check) }
  }, [signedIn, catalog?.revision])
  const [networkEntry, setNetworkEntry] = useState(0)
  const [selected, setSelected] = useState<{ id: string; kind: 'node' | 'edge' }>({ id: 'VYRA', kind: 'node' })
  const [highlights, setHighlights] = useState<string[]>([])
  const [draft, setDraft] = useState(defaultScenario)
  const [draftPortfolio, setDraftPortfolio] = useState<PortfolioChoice>('current')
  const [snapshot, setSnapshot] = useState<RunSnapshot | null>(null)
  const [previous, setPrevious] = useState<RunSnapshot | null>(null)
  const [playing, setPlaying] = useState(false)
  const [step, setStep] = useState(0)
  const [question, setQuestion] = useState('')
  const [turns, setTurns] = useState<Turn[]>([])
  const transcript = useRef<HTMLDivElement>(null)
  const dialog = useRef<HTMLDialogElement>(null)
  const heading = useRef<HTMLHeadingElement>(null)
  const pendingFocus = useRef(false)
  const listPositions = useRef(new Map<Route, number>())
  const currentRoute = useRef<Route>(route)
  const stockBackRoute = useRef<Page>('Companies')

  useEffect(() => {
    const oldRestoration = window.history.scrollRestoration
    window.history.scrollRestoration = 'manual'
    function sync() { listPositions.current.set(currentRoute.current, window.scrollY); pendingFocus.current = true; setStockId(stockFromHash()); setNewsId(newsFromHash()); setRequestedRoute(routeFromHash()) }
    window.addEventListener('hashchange', sync)
    return () => { window.removeEventListener('hashchange', sync); window.history.scrollRestoration = oldRestoration }
  }, [])
  useLayoutEffect(() => { document.documentElement.dataset.theme = dark ? 'dark' : 'light' }, [dark])
  useLayoutEffect(() => {
    const previous = currentRoute.current
    currentRoute.current = route
    if (pendingFocus.current) {
      if (previous !== route || route !== 'Market News') window.scrollTo(0, ['Companies', 'Stock Screener', 'Sector Heatmap', 'Market News', 'Watchlists'].includes(route) ? listPositions.current.get(route) ?? 0 : 0)
      heading.current?.focus({ preventScroll: true })
      pendingFocus.current = false
    }
  }, [route, requestedRoute, stockId, newsId])
  useEffect(() => { if (turns.length && transcript.current) transcript.current.scrollTop = transcript.current.scrollHeight }, [turns])

  const total = holdings.reduce((sum, h) => sum + holdingValue(h), 0)
  const owns = useMemo(() => holdings.map(h => h.id), [holdings])
  const scenario = snapshot?.scenario ?? defaultScenario
  const played = snapshot !== null
  const simulationHoldings = snapshot?.holdings ?? holdings
  const simulationOwned = useMemo(() => simulationHoldings.map(h => h.id), [simulationHoldings])
  const results = useMemo(() => scenarioResults(simulationHoldings, scenario), [simulationHoldings, scenario])
  const comparison = useMemo(() => previous ? scenarioResults(previous.holdings, previous.scenario) : null, [previous])
  const impacts = useMemo(() => riskService.simulate(scenario), [scenario])
  const last = Math.max(...impacts.map(i => i.step))
  const visibleImpacts = useMemo(() => impacts.filter(i => i.step <= step), [impacts, step])
  const rows = useMemo(() => riskService.losses(holdings, scenario).sort((a, b) => b.loss - a.loss), [holdings, scenario])
  const loss = rows.reduce((sum, h) => sum + h.loss, 0)
  const currentLoss = results.rows.reduce((sum, h) => sum + (h.step !== undefined && h.step <= step ? h.loss : 0), 0)
  const concentration = total ? Math.max(...holdings.map(holdingValue)) / total : 0
  const affected = rows.filter(r => r.loss > 0).length
  const analytics = useMemo(() => riskService.monteCarlo(holdings, scenario), [holdings, scenario])
  const previewLinks = riskService.links.filter(l => owns.includes(l.from) || owns.includes(l.to))
  const unverified = previewLinks.filter(l => !l.verified).length
  const alerts: RiskAlert[] = [
    ...(affected ? [{ title: 'Scenario exposure', detail: `${company(scenario.origin).name} could affect ${affected} of your ${holdings.length} holdings.`, type: 'high', area: 'simulator' } as const] : []),
    ...(concentration >= .25 ? [{ title: 'Holding concentration', detail: `Your largest position is ${percent(concentration)} of your portfolio.`, type: 'watch', area: 'portfolio' } as const] : []),
    ...(unverified ? [{ title: 'Evidence to review', detail: `${unverified} ${unverified === 1 ? 'relationship is' : 'relationships are'} unverified in the mock dataset.`, type: 'info', area: 'network' } as const] : []),
    ...watchlists.flatMap(list => Object.entries(list.alerts).flatMap(([id, rule]) => {
      const stock = watchedSecurities.get(id), price = stock?.price ?? null
      return thresholdMet(price, rule) && price !== null ? [{ id: `threshold:${list.id}:${id}:${rule.direction}:${rule.target}`, title: `${stock?.symbol ?? id} price threshold met`, detail: `${list.name} · ${stock?.quoteVenue ?? (stock?.quoteVenue === null ? 'Catalog' : 'Demo')} close ${money(price)} · Target ${rule.direction === 'above' ? '≥' : '≤'} ${money(rule.target)}`, type: 'watch', area: 'watchlists' } as const] : []
    })),
  ]
  const unread = alerts.filter(a => enabledAlerts[a.type] && !seen.includes(alertId(a))).length
  const settingsEntry = settingsPages.find(item => item.name === page)
  const [eyebrow, defaultTitle, description] = settingsEntry ? ['WORKSPACE SETTINGS', settingsEntry.name, settingsEntry.description] : headings[page as Exclude<Page, SettingsPage>]
  const title = page === 'Stock Details' && activeStock ? activeStock.name : defaultTitle
  const openAssistant = () => { if (!dialog.current?.open) dialog.current?.showModal() }
  function dashboardGo(next: 'simulator' | 'portfolio' | 'network' | 'analytics' | 'reports' | 'assistant' | 'companies' | 'news' | 'heatmap' | 'watchlists') {
    if (next === 'assistant') { openAssistant(); return }
    if (next === 'network') { openNetwork(); return }
    const destinations = { simulator: 'Simulator', portfolio: 'My Portfolio', analytics: 'Analytics', reports: 'Reports', companies: 'Companies', news: 'Market News', heatmap: 'Sector Heatmap', watchlists: 'Watchlists' } as const
    go(destinations[next])
  }
  async function refresh() {
    if (refreshing) return
    const controller = new AbortController()
    refreshAbort.current = controller
    setRefreshing(true); setRefreshError('')
    try { setUpdated(await riskService.marketSnapshot(controller.signal)) }
    catch { if (!controller.signal.aborted) setRefreshError('Could not refresh the mock snapshot. The previous data is still shown.') }
    finally { if (!controller.signal.aborted) setRefreshing(false) }
  }

  useEffect(() => {
    if (!playing) return
    const timer = window.setTimeout(() => {
      if (step >= last) setPlaying(false)
      else setStep(s => Math.min(last, s + 1))
    }, 1050)
    return () => window.clearTimeout(timer)
  }, [playing, step, last])

  function go(next: Route) {
    setNotice('')
    const nextHash = pageHash(next)
    if (next !== requestedRoute || window.location.hash !== nextHash) {
      listPositions.current.set(route, window.scrollY)
      pendingFocus.current = true
      window.history.pushState(window.history.state, '', nextHash)
      setRequestedRoute(next)
      setNewsId('')
    }
  }
  async function authenticate(email: string, password: string, name?: string) {
    const next = await request<Account>(name === undefined ? 'auth/login' : 'auth/register', { email, password })
    const saved = await loadWorkspace(next)
    openAccount(next, saved, name)
    if (isEntryRoute(requestedRoute)) go('Dashboard')
  }

  async function saveWorkspace() {
    if (!account || accountBusy) return
    setAccountBusy(true)
    setAccountNotice('')
    try {
      const result = await request<{ revision: number }>('auth/workspace', { ...workspaceContent, owner: account.id, revision }, 'PUT')
      setRevision(result.revision)
      setSavedContent(JSON.stringify(workspaceContent))
      setAccountNotice('Workspace saved.')
    } catch (error) {
      setAccountNotice(error instanceof Error ? error.message : 'Unable to save workspace.')
    } finally {
      setAccountBusy(false)
    }
  }

  function openWorkspace(target: 'Dashboard' | 'Simulator' = 'Dashboard') {
    go(signedIn && !onboarded ? 'Onboarding' : target)
  }
  function exitSession(showLogin = false) {
    if (account) {
      if (accountBusy || (workspaceDirty && !confirm('Sign out and discard unsaved workspace changes?'))) return
      setAccountBusy(true)
      request('auth/logout', {}).then(() => {
        // A new app instance discards every in-memory record from the previous account.
        setSavedContent(JSON.stringify(workspaceContent))
        setAccount(null)
        window.history.replaceState(null, '', '#login')
        window.setTimeout(() => window.location.reload(), 0)
      }).catch(error => {
        setAccountNotice(error instanceof Error ? error.message : 'Unable to sign out.')
        setAccountBusy(false)
      })
      return
    }
    setPlaying(false)
    go(showLogin ? 'Login' : 'Landing')
  }
  function finishSetup({ name, holdings, method }: PortfolioSetup) {
    const id = crypto.randomUUID()
    setPortfolios(items => {
      const normalized = new Set(items.map(item => item.name.toLowerCase()))
      let available = name, suffix = 2
      while (normalized.has(available.toLowerCase())) available = `${name.slice(0, 40)} (${suffix++})`
      return [...items, { id, name: available, holdings, market: 'demo' }]
    })
    selectPortfolio(id)
    setSnapshot(null); setPrevious(null); setDraft(defaultScenario); setDraftPortfolio('current'); setStep(0); setPlaying(false)
    const positions = `${holdings.length} ${holdings.length === 1 ? 'holding' : 'holdings'}`
    setSetupNotice(method === 'csv' ? `Imported ${positions} from CSV.` : method === 'sample' ? `Added ${positions} from the sample portfolio.` : 'No holdings yet. Add or import them in My Portfolio.')
    setOnboarded(true)
    if (isEntryRoute(requestedRoute)) go('Dashboard')
    else pendingFocus.current = true
  }
  function select(id: string, kind: 'node' | 'edge') { setSelected({ id, kind }) }
  function run(e: FormEvent) {
    e.preventDefault()
    setPrevious(snapshot ?? { scenario: defaultScenario, holdings, portfolio: 'current' })
    setSnapshot({ scenario: { ...draft }, holdings: draftPortfolio === 'current' ? holdings : industrialPortfolio, portfolio: draftPortfolio })
    setStep(0)
    setPlaying(riskService.simulate(draft).some(i => i.step > 0) && !window.matchMedia('(prefers-reduced-motion: reduce)').matches)
  }
  function changeStep(next: number) { setPlaying(false); setStep(Math.max(0, Math.min(last, next))) }
  function setHoldings(update: (items: Holding[]) => Holding[]) {
    setPortfolios(list => list.map(p => p.id === activePortfolio.id ? { ...p, market: exchangePortfolio ? 'exchange' : 'demo', holdings: update(p.holdings) } : p))
  }
  function selectPortfolio(id: string) {
    setTurns([])
    importSequence.current++
    setImportBusy(false)
    setPortfolioId(id); setPortfolioName(''); setConfirmRemoval(false); setPendingHolding(''); setPendingImport(null); setImportError(''); setEditingHolding(null); setDraftHolding({ id: 'VYRA', shares: '10', cost: '' }); setNotice(''); setSetupNotice('')
  }
  function savePortfolio(mode: 'add' | 'rename') {
    const name = portfolioName.trim()
    if (!name) return setNotice('Enter a portfolio name first.')
    if (portfolios.some(p => (mode === 'add' || p.id !== activePortfolio.id) && p.name.toLowerCase() === name.toLowerCase())) return setNotice('A portfolio with that name already exists.')
    if (mode === 'add') {
      const id = crypto.randomUUID()
      setPortfolios(list => [...list, { id, name, holdings: [] }])
      selectPortfolio(id)
    } else {
      setPortfolios(list => list.map(p => p.id === activePortfolio.id ? { ...p, name } : p))
      setPortfolioName('')
    }
    setConfirmRemoval(false)
    setNotice(`${name} ${mode === 'add' ? 'created' : 'renamed'}.`)
  }
  async function readCsv(file: File) {
    const sequence = ++importSequence.current
    setImportBusy(true); setPendingImport(null); setImportError('')
    try {
      const rows = await readPortfolioCsv(file)
      if (sequence === importSequence.current) setPendingImport({ portfolio: activePortfolio.id, name: file.name, rows })
    } catch (error) { if (sequence === importSequence.current) setImportError(error instanceof Error ? error.message : 'Could not read the CSV file.') }
    finally { if (sequence === importSequence.current) setImportBusy(false) }
  }
  function save(e: FormEvent) {
    e.preventDefault()
    const shares = Number(draftHolding.shares)
    if (!Number.isInteger(shares) || shares < 1 || shares > 10000000) return setNotice('Enter a whole number of shares from 1 to 1,00,00,000.')
    const cost = draftHolding.cost === '' ? sampleCost(draftHolding.id) : Number(draftHolding.cost)
    if (!Number.isFinite(cost) || cost <= 0 || cost > 10000000) return setNotice('Enter a cost per share from ₹0.01 to ₹1,00,00,000.')
    setHoldings(items => [...items.filter(h => h.id !== draftHolding.id), { id: draftHolding.id, shares, cost }])
    setEditingHolding(null)
    setDraftHolding({ id: 'VYRA', shares: '10', cost: '' })
    setNotice(`${company(draftHolding.id).name} updated.`)
  }
  function createExchangePortfolio() {
    if (portfolios.length >= 30) return
    const id = crypto.randomUUID()
    const name = portfolios.some(p => p.name === 'Exchange portfolio') ? 'Exchange portfolio ' + (portfolios.length + 1) : 'Exchange portfolio'
    setPortfolios(items => [...items, { id, name, holdings: [], market: 'exchange' }])
    selectPortfolio(id)
  }

  function addExchangeHolding(id: string) {
    if (exchangePortfolio) setPortfolios(items => items.map(p => p.id === activePortfolio.id ? { ...p, market: 'exchange' } : p))
    else {
      const existing = portfolios.find(p => p.market === 'exchange')
      if (existing) selectPortfolio(existing.id)
      else if (portfolios.length < 30) createExchangePortfolio()
      else return
    }
    setExchangeSelection(id)
    setExchangeEditor(n => n + 1)
    go('My Portfolio')
  }

  function openStock(stock: Stock) {
    if (page === 'Stock Details' && stock.id === stockId) return
    listPositions.current.set(route, window.scrollY)
    if (['Companies', 'Stock Screener', 'Sector Heatmap', 'Market News', 'Watchlists', 'Data Coverage'].includes(page)) stockBackRoute.current = page
    pendingFocus.current = true
    window.history.pushState(window.history.state, '', `#stock/${encodeURIComponent(stock.id)}`)
    setStockId(stock.id)
    setDetailVenue(stock.quoteVenue ?? null)
    setRequestedRoute('Stock Details')
  }
  function inspect(id: string) { const stock = watchedSecurities.get(id); if (stock) openStock(stock) }
  function openNews(id: string) {
    const hash = `#news/${encodeURIComponent(id)}`
    if (window.location.hash === hash) return
    window.history.pushState(window.history.state, '', hash)
    setNewsId(id)
    setRequestedRoute('Market News')
  }
  function closeNews() {
    if (!window.location.hash.startsWith('#news/')) return
    window.history.replaceState(window.history.state, '', pageHash('Market News'))
    setNewsId('')
  }
  function toggleWatch(id: string) {
    setWatchlists(lists => lists.map((list, i) => {
      if (i !== 0) return list
      if (!list.symbols.includes(id)) return { ...list, symbols: [...list.symbols, id] }
      const alerts = { ...list.alerts }; delete alerts[id]
      return { ...list, symbols: list.symbols.filter(symbol => symbol !== id), alerts }
    }))
  }
  function openNetwork() { setNetworkEntry(n => n + 1); go('Network') }
  function ask(text: string) {
    const input = text.trim().slice(0, 300)
    if (!input) return
    const lower = input.toLowerCase()
    if (exchangePortfolio) {
      const coverage = catalog?.coverage
      let answer: Omit<Turn, 'question'>
      if (/performance|precision|recall|backtest|calibrat|model/.test(lower)) {
        answer = { text: 'The historical model estimates relative underperformance over 20 sessions. Its validation score and uncertainty ranges are in Model Performance. The longer bootstrap range includes zero, so the estimates are exploratory.', sources: [{ label: 'Model Performance', page: 'Model Performance' }] }
      } else if (/filing|news|announcement|dividend|split/.test(lower)) {
        answer = { text: 'Market News shows saved exchange filings. Filter by exchange or event type and open the original announcement for the details. The event labels come from filing wording.', sources: [{ label: 'Exchange announcements', page: 'Market News' }] }
      } else if (/data source|where.*data|live data|real data|price date/.test(lower)) {
        answer = { text: coverage ? `The saved raw closes are dated ${coverage.venue_end.NSE} for NSE and ${coverage.venue_end.BSE} for BSE. Separate adjusted histories support the selected research stocks.` : 'The exchange snapshot is still loading.', sources: [{ label: 'Data Sources & Coverage', page: 'Data Coverage' }] }
      } else if (/report|export|pdf|csv/.test(lower)) {
        answer = { text: 'Use Risk Reports to compare historical allocations and download a PDF. My Portfolio exports shares, quote venue, date and value to CSV.', sources: [{ label: 'Risk Reports', page: 'Reports' }, { label: 'My Portfolio', page: 'My Portfolio' }] }
      } else if (/shock|loss|value at risk|shortfall|monte carlo/.test(lower)) {
        answer = { text: 'Run a specified shock in Risk Analytics to compare loss frequency, tail loss and drawdown with the same baseline simulation. An adjusted history is required for each holding.', sources: [{ label: 'Risk Analytics', page: 'Analytics' }] }
      } else if (/supplier|customer|disclos|network/.test(lower)) {
        answer = { text: 'Company Network lists reported customer–supplier links with source documents. A missing sales share remains unknown. Simulation links use separate hypothetical assumptions.', sources: [{ label: 'Disclosed relationships', page: 'Network' }] }
      } else if (/portfolio|hold|expos|largest|weight|value/.test(lower) && exchangeValue) {
        const ordered = Object.entries(exchangeValue.values).sort(([, a], [, b]) => b - a)
        const [largestId, largestValue] = ordered[0] ?? []
        const subtotal = ordered.reduce((sum, [, value]) => sum + value, 0)
        const largest = largestId ? stocksById.get(largestId) : undefined
        answer = { text: exchangeValue.missing.length
          ? `A full valuation is unavailable because ${exchangeValue.missing.length} holdings lack a usable quote. The priced subtotal is ${money(subtotal)}.`
          : largest ? `${largest.name} is the largest holding by saved close value, at ${money(largestValue)} or ${percent(largestValue / subtotal)} of ${activePortfolio.name}.`
            : 'This portfolio has no holdings yet. Add shares in My Portfolio to see its valuation and concentration.',
          sources: [{ label: 'Holdings and quote dates', page: 'My Portfolio' }], ids: largest ? [largest.id] : [] }
      } else {
        answer = { text: 'Ask about the current portfolio value, its largest holding, exchange filings, supplier disclosures, or the model evaluation.', sources: [{ label: 'Workspace help', page: 'Help' }] }
      }
      setTurns(items => [...items, { question: input, ...answer }])
      setQuestion('')
      return
    }
    const named = riskService.companies.find(c => lower.includes(c.name.toLowerCase()) || lower.split(/\W+/).includes(c.id.toLowerCase()))
    const top = rows.find(r => r.loss > 0)
    const target = named?.id ?? top?.id ?? scenario.origin
    const impacted = impacts.find(i => i.id === target)
    const related = impacted?.link
    let response: Omit<Turn, 'question'>
    if (/performance|precision|recall|pr.auc|calibrat|backtest|f1|confusion|model version/.test(lower)) {
      response = { text: 'Model Performance compares two illustrative versions using the same synthetic test window. Use the Alert threshold control to see how precision, recall, and F1 change. PR-AUC summarizes ranking across thresholds. These are example numbers, not measured results for the demo predictor.', sources: [{ label: 'Model Performance · Evaluation and limitations', page: 'Model Performance' }, { label: 'Glossary · Metric definitions', page: 'Glossary' }] }
    } else if (/data source|sources|where.*data|fictional|live data|real data/.test(lower)) {
      response = { text: 'Stock Explorer and Market News use saved exchange records. The selected demo portfolio uses illustrative prices, network links and model examples. For recorded prices and research results, select an exchange portfolio.', sources: [{ label: 'Data Sources · Dataset descriptions', page: 'Data Sources' }, { label: 'Privacy · Session data', page: 'Privacy' }] }
    } else if (/report|export|pdf|excel|csv/.test(lower)) {
      response = { text: 'Risk Reports previews the active portfolio under the latest scenario (or the example scenario if none has been run). Choose PDF, CSV, or Excel to download the snapshot, including estimates and scenario evidence.', sources: [{ label: 'Risk Reports · Preview and export', page: 'Reports' }] }
    } else if (/value at risk|\bvar\b|shortfall|monte carlo/.test(lower)) {
      response = { text: `For ${activePortfolio.name}, the simulated 95% Value at Risk is ${money(analytics.var95)}. The average in the worst 5% of draws is ${money(analytics.tail)}. Both depend on the current scenario and synthetic assumptions.`, sources: [{ label: 'Risk Analytics · Monte Carlo v0.1', page: 'Analytics' }, { label: 'Glossary · VaR and Expected Shortfall', page: 'Glossary' }] }
    } else if (named || /risk|loss|shock|expos|hold|portfolio|spread|affect/.test(lower)) {
      const exposureQuestion = !named && /most|largest|top/.test(lower)
      const summary = named ? `${named.name} has ${impacted ? `an estimated ${percent(impacted.stress)} price drop` : 'no modelled price drop'} in this scenario.`
        : exposureQuestion ? top ? `${company(top.id).name} has the largest estimated loss in ${activePortfolio.name}: ${money(top.loss)}.` : `No holdings in ${activePortfolio.name} have a modelled loss in this scenario.`
          : `The ${scenario.type.toLowerCase()} shock at ${company(scenario.origin).name} implies an estimated loss of ${money(loss)} for ${activePortfolio.name}${total ? ` (${percent(loss / total)})` : ''}.`
      response = { text: `${summary}${related ? ` ${depends(related)}. Stress travels in the opposite direction to that dependency.` : impacted?.step === 0 && (named || !exposureQuestion || top) ? ' The shock starts at this company.' : ''}`, sources: [{ label: 'Risk Reports · Current portfolio and scenario', page: 'Reports' }, ...(related ? [{ label: evidence(related), page: 'Network' as const, edge: related.id }] : []), { label: 'Data Sources · Dependency model v0.1', page: 'Data Sources' }], ids: named || top || !exposureQuestion ? [...new Set([target, scenario.origin, ...(related ? [related.from, related.to] : [])])] : [] }
    } else {
      response = { text: 'I couldn’t answer that from the demo data. Try asking about portfolio exposure, the current scenario, risk reports, or model evaluation.', sources: [{ label: 'Help · Workspace quick guides', page: 'Help' }] }
    }
    setTurns(items => [...items, { question: input, ...response }])
    setQuestion('')
  }
  async function askLocalModel() {
    const input=question.trim()
    if (!input || modelBusy || !account) return
    setModelBusy(true)
    setQuestion('')
    const portfolioName=activePortfolio.name
    const values=Object.entries(exchangeValue?.values ?? {}).sort(([,a],[,b])=>b-a)
    const facts=values.slice(0,12).map(([id,value]) => [stocksById.get(id)?.symbol ?? id, Math.round(value)])
    const subtotal=values.reduce((sum,[,value])=>sum+value,0)
    const sectors=new Map<string,number>()
    values.forEach(([id,value])=>{ const sector=stocksById.get(id)?.sector ?? 'Unknown'; sectors.set(sector,(sectors.get(sector)??0)+value) })
    try {
      const summary=JSON.stringify({ portfolioName, savedCloseDate: catalog?.coverage.end, holdingsInINR: facts,
        pricedSubtotalINR:Math.round(subtotal), pricedHoldings:values.length, topSectorValuesINR:[...sectors].sort(([,a],[,b])=>b-a).slice(0,6).map(([name,value])=>[name,Math.round(value)]),
        missingPrices: exchangeValue?.missing.length, scope: exchangePortfolio ? 'saved exchange closes' : 'illustrative demo' })
      const result=await request<{ answer: string; source: string }>('provider/research',{question:input,summary})
      setTurns(items => [...items,{question:input,text:result.answer,sources:result.answer.includes('https://') ? [{label:'Supplier study and evaluation',page:'Model Performance'}] : [{label:'Check against My Portfolio',page:'My Portfolio'}]}])
    } catch (error) {
      setTurns(items => [...items,{question:input,text:error instanceof Error ? error.message : 'Unable to reach the local model.',sources:[]}])
    } finally {
      setModelBusy(false)
    }
  }

  const reportDate = new Intl.DateTimeFormat('en-IN', { dateStyle: 'long' }).format(new Date())
  async function download(previousExport?: ReportExport) {
    if (exporting) return
    const round = (n: number) => Math.round(n * 100) / 100
    const sheets: ReportSheet[] = [
      { title: 'Summary', rows: [['Metric', 'Value'], ['Portfolio', activePortfolio.name], ['Date', reportDate], ['Scenario', `${scenario.type} at ${company(scenario.origin).name}`], ['Severity (%)', scenario.severity], ['Duration (days)', scenario.duration], ['Spread depth', scenario.depth], ['Portfolio value (INR)', round(total)], ['Estimated loss (INR)', round(loss)], ['Affected holdings', affected], ['Average loss (INR)', round(analytics.average)], ['95% Value at Risk (INR)', round(analytics.var95)], ['95% Expected Shortfall (INR)', round(analytics.tail)], ['Chance of loss over 10% (%)', round(analytics.over10 * 100)], ['Models', 'Dependency propagation v0.1 and Monte Carlo v0.1'], ['Disclaimer', 'Fictional data. Estimates are not investment advice.']] },
      { title: 'Holdings', rows: [['Company', 'Ticker', 'Shares', 'Value (INR)', 'Weight (%)', 'Est. loss (INR)'], ...rows.map(r => [company(r.id).name, r.id, r.shares, round(r.value), round(total ? r.value / total * 100 : 0), round(r.loss)])] },
      { title: 'Scenario paths', rows: [['Step', 'Company', 'Est. drop (%)', 'Dependency', 'Evidence'], ...impacts.map(i => [i.step, company(i.id).name, round(i.stress * 100), i.link ? depends(i.link) : 'Shock origin', i.link ? evidence(i.link) : ''])] },
    ]
    const output = previousExport ?? { id: crypto.randomUUID(), format, name: activePortfolio.name, date: new Date(), sheets }
    setExporting(true); setExportStatus('')
    try {
      const { exportReport } = await import('./report-export')
      await exportReport(output.format, output.sheets, 'RippleRisk-portfolio-report')
      if (!previousExport) setExports(items => [output, ...items].slice(0, 20))
      setExportStatus(`${output.format} export ready. Check your browser downloads.`)
    } catch { setExportStatus(`Could not export ${output.format}. Please try again.`) }
    finally { setExporting(false) }
  }

  const simulatorGraph = <Suspense fallback={<RippleLoading>Loading the graph…</RippleLoading>}><NetworkGraph nodes={riskService.companies} links={riskService.links} owned={simulationOwned} impacts={visibleImpacts} dark={dark} spread playing={playing} speedMs={1050} selected={selected.id} highlighted={highlights} onSelect={select} /></Suspense>
  const portfolioPicker = <label className="grid gap-1 text-sm font-medium">Active portfolio<select className={control} value={activePortfolio.id} onChange={e => selectPortfolio(e.target.value)}>{portfolios.map(p => <option value={p.id} key={p.id}>{p.name}</option>)}</select></label>
  const exposureTable = <div role="region" aria-label="Portfolio exposure table" tabIndex={0} className="table-scroll overflow-auto px-4 pb-3 sm:px-5"><table className="w-full table-fixed text-left text-sm"><thead className="text-muted"><tr><th className="w-[43%] pb-2 font-medium">Holding</th><th className="pb-2 text-right font-medium">Weight</th><th className="pb-2 text-right font-medium">Est. loss</th></tr></thead><tbody>
    {rows.map(r => <tr key={r.id} className="border-t border-line"><th scope="row" className="font-medium"><button className="min-h-11 text-left text-primary hover:underline" onClick={() => inspect(r.id)}>{company(r.id).name}</button></th><td className="text-right">{percent(r.value / total)}</td><td className={`text-right ${r.loss ? 'text-risk' : 'text-muted'}`}>{money(r.loss)}</td></tr>)}
  </tbody></table>{!rows.length && <p className="py-5 text-sm text-muted">No holdings yet. Add a company in My Portfolio.</p>}</div>

  if (checkingAccount) return <RippleLoading>Checking your session…</RippleLoading>
  if (entryRoute) return <EntryFlow route={entryRoute} dark={dark} toggleTheme={() => setDark(!dark)} heading={heading} go={go} identity={identity} signedIn={signedIn} onboarded={onboarded} openWorkspace={() => openWorkspace()} openSimulator={() => openWorkspace('Simulator')} authenticate={authenticate} finish={finishSetup} />

  const stockActions: TableActions = { open: openStock, watch: dashboardWatchlist.symbols, toggleWatch, comparisonUniverse: watchUniverse, setCompare, liveQuotes: providerStatus?.quotes, add: id => {
    const current = holdings.find(h => h.id === id)
    setEditingHolding(current?.id ?? null)
    setDraftHolding({ id, shares: String(current?.shares ?? 10), cost: current?.cost === undefined ? '' : String(current.cost) })
    go('My Portfolio')
  } }
  const exchangeWorkbench = exchangePortfolio && ['Simulator', 'Analytics', 'Monte Carlo', 'Portfolio Analysis', 'Reports'].includes(page)
  const exchangePage = exchangePortfolio && ['Dashboard', 'My Portfolio', 'Network', 'AI Risk Predictor'].includes(page) || exchangeWorkbench
  const marketPage = exchangePage || ['Companies', 'Stock Screener', 'Sector Heatmap', 'Data Coverage', 'Model Performance'].includes(page)
    || (page === 'Stock Details' && (!activeStock || !!exchangeStock))
    || (page === 'Market News' && !newsId)
  const catalogBlocked = marketPage && page !== 'Market News' && !catalog
  return <Workspace marketSource={marketPage ? page === 'Market News' ? 'Exchange filings' : catalog?.coverage.end ? `Saved closes through ${catalog.coverage.end}` : 'Exchange snapshot' : undefined} page={page} dark={dark} toggleTheme={() => setDark(!dark)} updated={updated} unread={unread} alerts={alerts.filter(a => enabledAlerts[a.type])} initials={profile.split(/\s+/).slice(0, 2).map(word => Array.from(word)[0]).join('').toUpperCase()} profile={profile} openAssistant={openAssistant} go={go} stocks={stocks} inspect={openStock} openAlert={a => { setSeen(items => [...new Set([...items, alertId(a)])]); dashboardGo(a.area) }}>
    <div className="flex flex-wrap items-center justify-end gap-2 px-4 pt-2 text-sm sm:px-6">
      <span role="status" className={accountNotice ? 'text-muted' : 'sr-only'}>{accountNotice}</span>
      <button type="button" className={secondary} onClick={() => { setCatalogAttempt(value => value + 1); window.dispatchEvent(new Event('rr:market-updated')); setMarketNotice('Reloading the latest saved exchange snapshot…') }}><RotateCcw size={16} /> Refresh saved prices</button>
      {account && workspaceDirty && <button type="button" className={secondary} disabled={accountBusy} onClick={saveWorkspace}>
        {accountBusy ? 'Saving…' : 'Save workspace'}
      </button>}
      <button type="button" className={secondary} disabled={accountBusy} onClick={() => exitSession(true)}>Sign out</button>
    </div>
    <main id="workspace-content" tabIndex={-1} className="mx-auto max-w-[1680px] scroll-mt-28 px-4 pt-5 pb-5 sm:px-6 sm:pt-7 xl:px-8">
      <div className="mb-5 flex flex-wrap items-end justify-between gap-x-6 gap-y-3 border-b border-line pb-5">
        <div className="min-w-0 flex-[1_1_24rem]"><p className={`${eyebrowStyle} mb-2`}>{eyebrow}</p>
          <h1 ref={heading} tabIndex={-1} className={pageTitle}>{title}</h1>
          <p className="mt-2 max-w-2xl text-[15px] leading-relaxed text-muted">{description}</p></div>
        {page === 'Dashboard' && !exchangePortfolio ? <div className="flex flex-wrap items-center gap-2 sm:gap-3"><button className={primary} onClick={() => go('Simulator')}><Zap size={16} /> Run a simulation</button><button className={iconButton} aria-label="Refresh mock data" title="Refresh mock data" disabled={refreshing} onClick={refresh}><RotateCcw size={17} /></button><span role="status" className="sr-only">{refreshing ? 'Refreshing mock data…' : `Demo updated ${snapshotTime(updated)}`}</span></div> : page === 'Network' && !exchangePortfolio ? <Badge><Network size={14} /> Fictional pilot dataset</Badge> : page === 'AI Risk Predictor' ? <button className={secondary} onClick={() => go('Model Performance')}><ChartNoAxesCombined size={17} /> Model Performance</button> : page === 'Simulator' ? <Badge tone="amber"><ShieldAlert size={14} /> Hypothetical simulation</Badge> : null}
      </div>

      {marketNotice && <p role="status" className="mb-4 text-sm text-muted">{marketNotice}</p>}
      {shareStatus?.shared && <div className="mb-4 rounded-lg border border-line bg-depth p-3 text-sm text-muted"><strong className="text-ink">Automatic saved-data refresh</strong> · Checks committed public updates every 15 minutes while this laptop is online. Status: {shareStatus.status.replaceAll('_', ' ')}.{shareStatus.last_success && <span> Last completed market refresh: {new Date(shareStatus.last_success).toLocaleString('en-IN', {timeZone:'Asia/Kolkata'})} IST.</span>}{shareStatus.status === 'failed' && <p className="text-risk">The latest check failed. The previous verified snapshot is retained.</p>}{shareStatus.status === 'partial' && <p>Market data refreshed; one or more document or ledger steps need a retry.</p>}<p>Saved closes are not a live quote feed. Open pages check for changes every minute.</p></div>}

      {page === 'Dashboard' && exchangePortfolio && catalog && exchangeValue && <>
        {providerStatus?.quotes === false && <p role="status" className="mb-4 rounded-lg border border-line bg-depth p-3 text-sm text-muted"><strong className="text-ink">Live market feed unavailable.</strong> This dashboard uses saved exchange closes through {catalog.coverage.end}. Portfolio values and charts do not update with live trades.</p>}
        {exchangeValue.missing.length > 0 && <p className="mb-4 rounded-lg bg-warn-bg p-3 text-warn">A complete valuation needs a saved close for every holding. See My Portfolio for missing prices.</p>}
        <div className="mb-4">{portfolioPicker}</div>
        {providerStatus?.quotes && <div className="mb-4"><ProviderQuotes /></div>}
        <ExchangeOverview stocks={stocks} c={catalog.coverage} h={exchangeValue.missing.length ? {} : exchangeValue.values} inspect={openStock} open={hash => go(pageFromHash('#' + hash))} />
      </>}
      {page === 'Dashboard' && !exchangePortfolio && <>
        {refreshError && <p role="alert" className="mb-4 rounded-lg bg-risk-bg p-3 text-sm text-risk">{refreshError}</p>}
        {setupNotice && <div className="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-line bg-depth p-3 text-sm"><p className="wrap-anywhere" role="status"><strong>{activePortfolio.name}</strong> · {setupNotice}</p><div className="flex flex-wrap items-center gap-2"><button className={secondary} onClick={() => { setSetupNotice(''); go('My Portfolio') }}>View portfolio <ArrowRight size={16} /></button><button className={iconButton} aria-label="Dismiss setup confirmation" onClick={() => setSetupNotice('')}><X size={17} /></button></div></div>}
        <Dashboard holdings={holdings} portfolioName={activePortfolio.name} scenario={scenario} impacts={impacts} previewLinks={previewLinks} loss={loss} updated={updated} alerts={alerts} watchlist={dashboardWatchlist.symbols} watchUniverse={watchUniverse} watchlistName={dashboardWatchlist.name} onWatch={toggleWatch} onNavigate={dashboardGo} onCompany={inspect} onNews={openNews} onNode={id => { select(id, 'node'); openNetwork() }} />
      </>}
      {page === 'Analytics' && !exchangePortfolio && <div className="mb-4 flex flex-wrap gap-2"><button className={primary} onClick={() => go('Simulator')}><Zap size={16} /> Shock Simulator</button><button className={secondary} onClick={openAssistant}><Sparkles size={16} /> AI Assistant</button></div>}
      {page === 'Network' && exchangePortfolio && <DisclosedNetwork key={activePortfolio.id} stocks={stocks} holdings={exchangeValue?.missing.length ? {} : exchangeValue?.values} />}
      {page === 'Network' && !exchangePortfolio && <DependencyNetwork key={networkEntry} holdings={holdings} dark={dark} selection={selected} onSelect={select} highlighted={highlights} latest={snapshot?.scenario} inspect={inspect} simulate={next => { setDraft(next); setDraftPortfolio('current'); go('Simulator') }} />}

      {page === 'Simulator' && !exchangePortfolio && <div className="grid items-start gap-5 [reading-flow:grid-rows] xl:grid-cols-[minmax(0,1.85fr)_minmax(0,1fr)]">
        <div className="contents xl:grid xl:min-w-0 xl:gap-5">
          <section className={`${card} order-2 lg:order-none`}>
            <CardHead title="Shock propagation" subtitle={`${played ? 'Latest run' : 'Example scenario'} · ${scenario.type} at ${company(scenario.origin).name}`}><Badge>Step {step} / {last}</Badge></CardHead>
            {simulatorGraph}<Legend simulator />
            <div className="flex flex-wrap items-center gap-2 border-t border-line p-4">
              <button className={iconButton} aria-label="Previous step" disabled={step === 0} onClick={() => changeStep(step - 1)}><ArrowLeft size={17} /></button>
              <button className={secondary} disabled={last === 0} onClick={() => { if (playing) setPlaying(false); else { if (step === last) setStep(0); setPlaying(true) } }}>{playing ? <Pause size={15} /> : <Play size={15} />} {playing ? 'Pause' : step === last ? 'Replay' : 'Play'}</button>
              <button className={iconButton} aria-label="Next step" disabled={step === last} onClick={() => changeStep(step + 1)}><ArrowRight size={17} /></button>
              <input className="min-h-11 min-w-24 flex-1 accent-primary" aria-label="Propagation step" aria-valuetext={`Step ${step} of ${last}`} type="range" min="0" max={last || 1} value={step} disabled={last === 0} onChange={e => changeStep(Number(e.target.value))} />
            </div>
          </section>
          <section className={`${card} order-4 lg:order-none`}>
            <CardHead title="Portfolio impact" subtitle={`${portfolioLabels[snapshot?.portfolio ?? 'current']} · End-of-scenario estimate`}><Badge tone={results.loss > 0 ? 'red' : 'blue'}>{percent(results.before ? results.loss / results.before : 0)} estimated loss</Badge></CardHead>
            <dl className="grid grid-cols-1 gap-2 px-4 pb-4 min-[380px]:grid-cols-2 sm:px-5">
              {([['Value before', results.before], ['Value after', results.after], ['Direct loss', results.direct], ['Indirect loss', results.indirect]] as const).map(([label, value], index) => <div key={label} className={`min-w-0 rounded-md p-3 ${index > 1 && value > 0 ? 'bg-risk-bg text-risk' : 'bg-depth'}`}><dt className="text-sm font-medium">{label}</dt><dd className={`${figure} mt-1 text-lg font-medium wrap-anywhere`}>{money(value)}</dd></div>)}
            </dl>
            <p className="border-t border-line px-4 py-3 text-sm text-muted sm:px-5">{impacts.length} affected {impacts.length === 1 ? 'company' : 'companies'} in the network · {results.affectedHoldings} of {simulationHoldings.length} holdings affected. Direct loss comes from step 0; indirect loss travels through connections.</p>
            <div className="flex flex-wrap gap-2 border-t border-line px-4 py-3 sm:px-5"><p className="w-full text-sm text-muted">Analytics and reports apply this shock to your active portfolio.</p><button className={secondary} onClick={() => go('Analytics')}>Explore risk distribution <ArrowUpRight size={15} /></button><button className={secondary} onClick={() => go('Reports')}>Open risk report <ArrowUpRight size={15} /></button></div>
          </section>
          <section className={`${card} order-5 lg:order-none`}>
            <CardHead title="Scenario comparison" subtitle="Compare the latest run with the previous one. The first run is compared with the example." />
            {previous && comparison && snapshot ? <div className="grid gap-3 px-4 pb-4 sm:grid-cols-2 sm:px-5">
              <ComparisonCard label="Previous" snapshot={previous} result={comparison} />
              <ComparisonCard label="Latest" snapshot={snapshot} result={results} />
              {previous.portfolio !== snapshot.portfolio && <p className="text-sm text-muted sm:col-span-2">These runs use different portfolios. Loss percentages are relative to each run’s starting value.</p>}
            </div> : <p className="px-4 pb-5 text-sm text-muted sm:px-5">Run a scenario to compare loss, ending value and affected holdings.</p>}
          </section>
        </div>
        <div className="contents xl:grid xl:min-w-0 xl:gap-5">
          <section className={`${card} order-1 lg:order-none`}><CardHead title="Configure shock" subtitle="Choose a starting company, shock and portfolio." />
            <form onSubmit={run} className="grid gap-3 px-5 pb-5">
              <label className="grid gap-1 text-sm font-medium">Starting company<select className={control} value={draft.origin} onChange={e => setDraft({ ...draft, origin: e.target.value })}><CompanyOptions /></select></label>
              <label className="grid gap-1 text-sm font-medium">Shock type<select aria-describedby="shock-type-detail" className={control} value={draft.type} onChange={e => setDraft({ ...draft, type: e.target.value as ShockType })}>{shocks.map(s => <option key={s}>{s}</option>)}</select></label>
              <p id="shock-type-detail" className="text-sm text-muted">{shockProfiles[draft.type].detail}</p>
              <label className="grid gap-1 text-sm font-medium">Portfolio<select className={control} value={draftPortfolio} onChange={e => setDraftPortfolio(e.target.value as PortfolioChoice)}><option value="current">Current portfolio ({holdings.length} holdings)</option><option value="industrial">Industrial sample ({industrialPortfolio.length} holdings)</option></select></label>
              <label className="grid gap-1 text-sm font-medium"><span className="flex justify-between gap-2">Intensity <strong>{draft.severity}%</strong></span><input type="range" className="min-h-11 min-w-0 accent-primary" min="5" max="90" step="5" value={draft.severity} onChange={e => setDraft({ ...draft, severity: +e.target.value })} /></label>
              <div className="grid gap-3 min-[390px]:grid-cols-2">
                <label className="grid gap-1 text-sm font-medium">Duration<select className={control} value={draft.duration} onChange={e => setDraft({ ...draft, duration: +e.target.value })}>{[7, 14, 30, 60, 90].map(n => <option key={n} value={n}>{n} days</option>)}</select></label>
                <label className="grid gap-1 text-sm font-medium">Spread depth<select className={control} value={draft.depth} onChange={e => setDraft({ ...draft, depth: +e.target.value })}><option value={0}>Direct only</option>{[1, 2, 3, 4].map(n => <option key={n} value={n}>{n} {n === 1 ? 'hop' : 'hops'}</option>)}</select></label>
              </div>
              <div className="flex gap-2"><button className={`${primary} flex-1`} type="submit"><Play size={15} /> Run simulation</button><button className={iconButton} type="button" aria-label="Reset scenario" onClick={() => { setDraft(defaultScenario); setDraftPortfolio('current'); setSnapshot(null); setPrevious(null); setStep(0); setPlaying(false) }}><RotateCcw size={16} /></button></div>
            </form>
          </section>
          <section className={`${card} order-3 lg:order-none`}><CardHead title="Affected companies" subtitle={`${visibleImpacts.length} of ${impacts.length} reached by step ${step}`} />
            <div className="px-5 pb-5 text-sm">
              <div className="mb-3 rounded-md border-s-2 border-risk bg-risk-bg p-3 text-risk" aria-live="polite"><p>Estimated portfolio loss at step {step}</p><strong className={`${figure} block text-2xl font-medium wrap-anywhere`}>{money(currentLoss)}</strong>{results.before > 0 && <span>{percent(currentLoss / results.before)} of portfolio value</span>}</div>
              {[...visibleImpacts].reverse().map(i => <div key={i.id} className="border-t border-line py-2"><button className="flex min-h-11 w-full items-center justify-between gap-2 text-left font-semibold hover:text-primary" aria-pressed={selected.id === i.id} onClick={() => select(i.id, 'node')}><span>{company(i.id).name}</span><span className="shrink-0 text-risk">−{percent(i.stress)}</span></button><p className="text-muted">{i.step === 0 ? 'Step 0 · Direct shock' : `Step ${i.step} · ${depends(i.link!)}`}{simulationOwned.includes(i.id) ? ' · In portfolio' : ''}</p>{selected.id === i.id && <div className="mt-2"><ShockPath impacts={visibleImpacts} id={i.id} origin={scenario.origin} /></div>}</div>)}
              {last === 0 && <p className="mt-2 text-muted">{scenario.depth === 0 ? 'Depth is set to direct impacts only.' : 'No connected company crosses the model’s stress threshold.'}</p>}
            </div>
          </section>
        </div>
      </div>}

      {page === 'My Portfolio' && exchangePortfolio && catalog && <ExchangePortfolio
        key={activePortfolio.id + ':' + exchangeEditor}
        portfolio={activePortfolio} stocks={stocks} coverage={catalog.coverage}
        initialStock={stocksById.get(exchangeSelection)} inspect={openStock} update={items => setHoldings(() => items)}
        controls={<section className={`${card} flex flex-wrap items-end gap-3 p-4`}>{portfolioPicker}
          <button className={secondary} onClick={createExchangePortfolio} disabled={portfolios.length >= 30}>New exchange portfolio</button>
          <button className={primary} onClick={() => go('Portfolio Analysis')}>Compare allocations</button>
          <button className={secondary} onClick={() => go('Simulator')}>Run simulation</button>
        </section>} />}
      {page === 'My Portfolio' && !exchangePortfolio && <>
        <section className={`${card} mb-5`}>
          <CardHead title="Portfolio workspace" subtitle={`${portfolios.length} ${portfolios.length === 1 ? 'portfolio' : 'portfolios'} · ${account ? 'Use Save workspace to keep changes' : 'Changes are kept only for this session'}`}><div className="flex flex-wrap gap-2"><button className={secondary} disabled={!holdings.length} onClick={() => { exportCsv('ripplerisk-holdings', [['ticker','shares','cost'], ...holdings.map(h => [h.id,h.shares,h.cost ?? sampleCost(h.id)])]); setNotice('Portfolio CSV downloaded.') }}><Download size={16} /> Export holdings</button><button className={secondary} onClick={() => go('Portfolio Analysis')}>View analysis <ArrowUpRight size={15} /></button></div></CardHead>
          <div className="grid items-end gap-3 px-5 pb-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto]">
            {portfolioPicker}
            <button type="button" className={secondary} onClick={createExchangePortfolio} disabled={portfolios.length >= 30}>New exchange portfolio</button>
            <label className="grid gap-1 text-sm font-medium">Portfolio name<input className={control} maxLength={45} placeholder="e.g. Long-term investments" value={portfolioName} onChange={e => setPortfolioName(e.target.value)} /></label>
            <div className="flex flex-wrap gap-2"><button className={primary} onClick={() => savePortfolio('add')}><Plus size={16} /> Add portfolio</button><button className={secondary} onClick={() => savePortfolio('rename')}>Rename</button><button className={`${secondary} text-risk disabled:text-muted`} aria-expanded={confirmRemoval} disabled={portfolios.length < 2} onClick={() => setConfirmRemoval(true)}>Remove</button></div>
            {confirmRemoval && <div className="flex flex-wrap items-center gap-2 rounded-lg bg-risk-bg p-3 text-sm lg:col-span-3"><p className="mr-auto">Remove <strong>{activePortfolio.name}</strong> and its holdings from this session?</p><button className={`${secondary} text-risk`} onClick={() => { setPortfolios(list => list.filter(p => p.id !== activePortfolio.id)); selectPortfolio(portfolios.find(p => p.id !== activePortfolio.id)!.id); setNotice(`${activePortfolio.name} removed.`) }}>Confirm removal</button><button className={secondary} autoFocus onClick={() => setConfirmRemoval(false)}>Cancel</button></div>}
            <p role="status" className="text-sm text-muted lg:col-span-3">{notice}</p>
          </div>
        </section>
        <div className="mb-5 grid gap-3 min-[380px]:grid-cols-2 xl:grid-cols-4"><Metric label="Portfolio value" value={money(total)} detail="Illustrative closing prices" icon={BriefcaseBusiness} /><Metric label="Invested amount" value={money(total - portfolioSummary.overall)} detail={`${holdings.length} positions · Including demo cost estimates`} icon={Network} /><Metric label="Daily gain or loss" value={holdings.length ? money(portfolioSummary.daily) : '—'} detail={holdings.length ? `${percent(portfolioSummary.dailyRate)} from prior mock close` : 'No holdings'} icon={Activity} /><Metric label="Overall return" value={holdings.length ? percent(portfolioSummary.overallRate) : '—'} detail={holdings.length ? `${money(portfolioSummary.overall)} versus invested` : 'No holdings'} icon={ChartNoAxesCombined} /></div>
        <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1.65fr)_minmax(0,1fr)]">
          <section className={card}><CardHead title="Your holdings" subtitle={`${activePortfolio.name} · Fictional closing prices`} />
            <div className="divide-y divide-line px-4 pb-4 sm:px-5">{holdings.length ? holdings.map(h => <article key={h.id} className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm"><div className="min-w-36 flex-1"><h3 className="font-semibold">{company(h.id).name}</h3><p className="text-muted">{h.shares} shares · {company(h.id).exchange}: {h.id}</p></div><div className="min-w-28 flex-1"><p className="font-semibold">{money(holdingValue(h))}</p><p className="text-muted">{percent(holdingValue(h) / total)} weight · {money(h.cost ?? sampleCost(h.id))}/share cost</p></div><div className="flex gap-2"><button className={secondary} onClick={() => { setEditingHolding(h.id); setDraftHolding({ id: h.id, shares: String(h.shares), cost: String(h.cost ?? sampleCost(h.id)) }); document.getElementById('holding-shares')?.focus() }}>Edit<span className="sr-only"> {company(h.id).name}</span></button><button aria-label={`Remove ${company(h.id).name}`} aria-expanded={pendingHolding === h.id} className={`${iconButton} text-risk`} onClick={() => setPendingHolding(h.id)}><X size={17} /></button></div>
              {pendingHolding === h.id && <div className="flex w-full flex-wrap items-center gap-2 rounded-lg bg-risk-bg p-3"><p className="flex-1">Remove {company(h.id).name} from this portfolio?</p><button autoFocus className={secondary} onClick={() => setPendingHolding('')}>Cancel</button><button className={`${secondary} text-risk`} onClick={() => { setHoldings(list => list.filter(item => item.id !== h.id)); if (editingHolding === h.id) { setEditingHolding(null); setDraftHolding({ id: 'VYRA', shares: '10', cost: '' }) }; setPendingHolding(''); setNotice(`${company(h.id).name} removed.`) }}>Confirm removal</button></div>}
            </article>) : <p className="py-4 text-sm text-muted">Your portfolio is empty. Add a holding to get started.</p>}</div>
          </section>
          <section className={card}><CardHead title={editingHolding ? `Edit ${company(editingHolding).name}` : 'Add or update a holding'} subtitle="Leave cost blank to use a synthetic cost basis." /><form onSubmit={save} className="grid gap-3 px-5 pb-5">
            <label className="grid gap-1 text-sm font-medium">Company<select className={control} disabled={!!editingHolding} value={draftHolding.id} onChange={e => setDraftHolding({ ...draftHolding, id: e.target.value })}><CompanyOptions /></select></label>
            <label className="grid gap-1 text-sm font-medium">Number of shares<input id="holding-shares" className={control} type="number" min="1" max="10000000" required step="1" value={draftHolding.shares} onChange={e => setDraftHolding({ ...draftHolding, shares: e.target.value })} /></label>
            <label className="grid gap-1 text-sm font-medium">Cost per share (₹)<input className={control} type="number" min=".01" max="10000000" step=".01" value={draftHolding.cost} onChange={e => setDraftHolding({ ...draftHolding, cost: e.target.value })} /></label>
            <button className={primary}><Plus size={16} /> Save holding</button>
            {editingHolding && <button className={secondary} type="button" onClick={() => { setEditingHolding(null); setDraftHolding({ id: 'VYRA', shares: '10', cost: '' }) }}>Cancel edit</button>}
          </form><div className="grid gap-2 border-t border-line px-5 py-4"><label htmlFor="holdings-csv" className="text-sm font-semibold">Import holdings from CSV</label><input id="holdings-csv" aria-describedby="csv-format" type="file" accept=".csv,text/csv" disabled={importBusy} className={`${control} w-full file:mr-2 file:font-semibold file:text-primary`} onChange={e => { const file = e.target.files?.[0]; if (file) void readCsv(file); e.target.value = '' }} /><p id="csv-format" className="text-sm text-muted">Use columns <code>ticker,shares,cost</code> (cost is optional). Existing tickers are replaced after confirmation.</p>
            {importBusy && <p role="status" className="text-sm text-muted">Validating CSV…</p>}{importError && <p role="alert" className="rounded-lg bg-risk-bg p-3 text-sm text-risk">{importError}</p>}
            {pendingImport?.portfolio === activePortfolio.id && <div className="grid gap-2 rounded-lg bg-depth p-3 text-sm"><p className="font-semibold wrap-anywhere">{pendingImport.name} · {pendingImport.rows.length} valid rows</p><ul className="divide-y divide-line">{pendingImport.rows.map(h => <li className="flex justify-between gap-2 py-2" key={h.id}><span>{h.id} · {h.shares} shares</span><span>{money(h.cost ?? sampleCost(h.id))}/share</span></li>)}</ul><div className="flex flex-wrap gap-2"><button className={primary} onClick={() => { const imported = pendingImport.rows; setHoldings(items => [...items.filter(h => !imported.some(row => h.id === row.id)), ...imported]); setPendingImport(null); setNotice(`Imported ${imported.length} ${imported.length === 1 ? 'holding' : 'holdings'} into ${activePortfolio.name}.`) }}>Confirm import</button><button className={secondary} onClick={() => setPendingImport(null)}>Cancel</button></div></div>}
            </div></section>
        </div>
      </>}

      {exchangeWorkbench && catalog && exchangeValue && <>
        <div className="mb-4">{portfolioPicker}</div>
        {exchangeValue.missing.length ? <section className={`${card} p-5`}>
          <p className="mb-3">A portfolio calculation needs a supported value for every holding. Check shares and saved prices in My Portfolio.</p>
          <button className={secondary} onClick={() => go('My Portfolio')}>Review holdings</button>
        </section> : <Workbench key={page + activePortfolio.id + JSON.stringify(exchangeValue.values)}
          page={page} h={exchangeValue.values} stocks={stocks} go={go} />}
      </>}
      {page === 'Portfolio Analysis' && !exchangePortfolio && <PortfolioAnalysisView holdings={holdings} scenario={scenario} dark={dark} picker={portfolioPicker} />}
      {page === 'AI Risk Predictor' && catalog && (exchangePortfolio || stocksById.has(predictionId))
        && <ExchangeResearch key={predictionId} stocks={stocks} id={predictionId} predict />}
      {page === 'AI Risk Predictor' && !exchangePortfolio && !stocksById.has(predictionId) && <ForecastView key={predictionId} defaultId={predictionId} />}
      {page === 'Model Performance' && <>
        <section className={card + ' mb-5 p-5'}><h2 className="text-xl font-semibold">Supplier disruption study</h2><p className="my-2 text-muted">Compare production cuts and recalls across six historical events. Inspect supplier evidence and download the predictions.</p><a className={secondary} href="/supplier-study.html">Explore event results</a></section>
        <section className={card + ' mb-5 p-5'}><h2 className="text-xl font-semibold">Prospective validation</h2><p className="my-2 text-muted">New supplier disclosures are recorded automatically. Forecasts are frozen before evaluation and scored only after 20 complete trading sessions.</p>{prospectiveStatus ? <div className="mt-3 grid gap-3 text-sm sm:grid-cols-3"><Metric label="Observed disclosures" value={prospectiveStatus.counts.observations.toLocaleString('en-IN')} detail="Baseline and new records" icon={Network} /><Metric label="Frozen forecasts" value={prospectiveStatus.counts.forecasts.toLocaleString('en-IN')} detail="Immutable predictions" icon={ChartNoAxesCombined} /><Metric label="Completed scores" value={prospectiveStatus.counts.results.toLocaleString('en-IN')} detail="20-session outcomes" icon={Activity} /></div> : <p className="mt-3 text-sm text-muted">Loading validation ledger…</p>}<p className="mt-3 text-xs text-muted">Discovery candidates: {prospectiveStatus?.discovery.filing_discovery.toLocaleString('en-IN') ?? '—'} · disruption events: {prospectiveStatus?.discovery.disruption_events.toLocaleString('en-IN') ?? '—'}</p></section>
      </>}
      {page === 'Model Performance' && graphStudy && <section className={card + ' mb-5 p-5'}><h2 className="text-xl font-semibold">Graph learning experiment</h2><p className="my-2 text-sm text-muted">Two-layer directed graph model · {graphStudy.events} historical test events · {graphStudy.rows} supplier observations. Lower Brier error is better.</p><div className="table-scroll overflow-x-auto" role="region" aria-label="Graph model comparison" tabIndex={0}><table className="w-full text-left text-sm"><thead><tr><th className="p-2">Model</th><th className="p-2">Brier error</th><th className="p-2">Average precision</th></tr></thead><tbody>{Object.entries(graphStudy.metrics).map(([name, score]) => <tr key={name}><td className="p-2">{({directed_gnn:'Directed GNN',no_edges:'No-edge neural model',historical_rate:'Historical event rate',guarded_graph:'Earlier-event guard'} as Record<string,string>)[name] ?? name}</td><td className="p-2">{score.brier.toFixed(4)}</td><td className="p-2">{(score.average_precision * 100).toFixed(2)}%</td></tr>)}</tbody></table></div><p className="mt-3 text-sm text-muted">The guard chooses graph influence using earlier events only. It reduced raw GNN error but still trails the historical-rate baseline. Neural results remain experimental and do not drive portfolio predictions.</p></section>}
      {page === 'Model Performance' && catalog && <ExchangeResearch stocks={stocks} id='' predict={false} />}
      {page === 'Monte Carlo' && !exchangePortfolio && <MonteCarloView key={activePortfolio.id} total={total} picker={portfolioPicker} />}
      {page === 'Watchlists' && <WatchlistView inspect={inspect} openNews={openNews} universe={watchUniverse} lists={watchlists} setLists={setWatchlists} updated={updated} />}

      {catalogBlocked && <section className={`${card} p-5`} aria-busy={!catalogError}>
        <p role={catalogError ? 'alert' : 'status'} className={catalogError ? 'text-sm text-risk' : 'text-sm text-muted'}>{catalogError || 'Loading the connected stock catalog…'}</p>
        {catalogError ? <button className={`${secondary} mt-3`} onClick={() => setCatalogAttempt(n => n + 1)}>Retry connection</button> : <RippleLoading>Waiting for the data service</RippleLoading>}
      </section>}
      {page === 'Companies' && catalog && <StockExplorer stocks={stocks} actions={stockActions} compare={compare} coverage={catalog.coverage} />}
      {page === 'Stock Screener' && catalog && <StockScreener stocks={stocks} actions={stockActions} compare={compare} saved={savedScreens} save={setSavedScreens} coverage={catalog.coverage} />}
      {page === 'Sector Heatmap' && catalog && <ExchangeScreen stocks={stocks} actions={stockActions} compare={compare} heat coverage={catalog.coverage} />}
      {page === 'Stock Details' && !catalogBlocked && (exchangeStock ? <ExchangeDetails key={stockId} s={exchangeStock}
        actions={stockActions} showProviderQuotes={providerStatus?.quotes} initialVenue={detailVenue ?? undefined} add={() => addExchangeHolding(exchangeStock.id)}
        predict={() => { setPredictionId(exchangeStock.id); go('AI Risk Predictor') }} back={() => go(stockBackRoute.current)} />
        : <StockDetails key={stockId} stock={activeStock} stocks={demoCatalog} actions={stockActions} back={() => go(stockBackRoute.current)} compare={id => { setCompare(items => [...new Set([id, ...items])].slice(0, 4)); go('Companies') }} network={id => { select(id,'node'); openNetwork() }} predict={id => { setPredictionId(id); go('AI Risk Predictor') }} news={() => go('Market News')} openNews={openNews} />)}
      {page === 'Market News' && !newsId && <Filings />}
      {page === 'Market News' && newsId && <div><MarketNews holdings={holdings} watch={[...new Set(watchlists.flatMap(list => list.symbols))]} updated={updated} openStock={inspect} articleId={page === 'Market News' ? newsId : ''} openArticle={openNews} closeArticle={closeNews} simulate={(origin, type) => { setDraft({ ...defaultScenario, origin, type }); go('Simulator') }} /></div>}
      {page === 'Data Coverage' && catalog && <section className={`${card} p-5`}>
        <h2 className="text-xl font-semibold">Saved exchange coverage</h2>
        <p className="mt-2 text-sm text-muted">{catalog.coverage.active.toLocaleString('en-IN')} active equities · {catalog.coverage.recent.toLocaleString('en-IN')} traded during the archive</p>
        {Object.entries(catalog.coverage.venue_end).map(([venue, end]) => <p className="mt-2 text-sm" key={venue}>{venue} · Latest session {end} · {catalog.coverage.sessions[venue]} archived sessions</p>)}
        <p className="mt-3 text-sm text-muted">{(catalog.coverage.active - catalog.coverage.recent).toLocaleString('en-IN')} active equities have no matching trades in the archive.</p>
        <p className="mt-2 text-sm text-muted">{Object.entries(catalog.coverage.by_source).filter(([source]) => source.includes('provisional')).reduce((count, [, n]) => count + n, 0).toLocaleString('en-IN')} sector labels are provisional.</p>
        <p className="mt-2 text-sm text-muted">Missing prices stay blank. Historical raw prices can reflect corporate actions.</p>
      </section>}
      {page === 'Data Coverage' && catalog && <div className="mt-4"><DataReview /></div>}
      {page === 'Analytics' && !exchangePortfolio && <>
        <div className="mb-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <Metric label="Average loss" value={money(analytics.average)} detail="Mean estimated loss across all simulations." icon={Activity} />
          <Metric label="95% Value at Risk" value={money(analytics.var95)} detail="Only 5% of simulations lose more than this." icon={ShieldAlert} />
          <Metric label="95% Expected Shortfall" value={money(analytics.tail)} detail="Average loss in the worst 5% of simulations." icon={ArrowDownRight} />
          <Metric label="Chance of losing over 10%" value={percent(analytics.over10)} detail="Share of simulations that lose over a tenth of your portfolio." icon={ChartNoAxesCombined} warning={analytics.over10 > 0} />
        </div>
        <section className={card}><CardHead title="Loss distribution" subtitle={`1,000 mock simulations · ${scenario.type} at ${company(scenario.origin).name} · ${scenario.severity}% severity`}><Badge>Monte Carlo model v0.1</Badge></CardHead>
          {total ? <RiskChart values={analytics.draws} kind="histogram" dark={dark} description={`Simulated loss distribution. Average ${money(analytics.average)} and 95% Value at Risk ${money(analytics.var95)}.`} /> : <p className="px-5 pb-5 text-sm text-muted">Add at least one holding to model a loss distribution.</p>}
          <p className="border-t border-line px-5 py-4 text-sm text-muted">All four predictions use Monte Carlo v0.1. Synthetic estimates are not calibrated to actual market outcomes. Not investment advice.</p>
        </section>
      </>}

      {page === 'Reports' && !exchangePortfolio && <div className="grid items-start gap-5 [reading-flow:grid-rows] xl:grid-cols-[minmax(0,1.75fr)_minmax(0,1fr)]">
        <section className={`${card} order-2 xl:order-1`}><CardHead title="Portfolio risk report" subtitle={`${activePortfolio.name} · ${reportDate}`}><Badge>Preview</Badge></CardHead>
          <div className="mx-5 mb-4 rounded-lg bg-depth p-4 text-sm"><p className="font-semibold">{scenario.type} at {company(scenario.origin).name} · {scenario.severity}% severity</p><p className="mt-1 text-muted">{scenario.duration} days · {scenario.depth ? `${scenario.depth} hops` : 'Direct only'} · {played ? 'Latest scenario' : 'Example scenario'}</p><p className="mt-1 text-muted">{money(total)} portfolio value · {money(loss)} estimated loss · {affected} affected holdings</p></div>
          {exposureTable}
          <div className="grid gap-2 border-t border-line p-5 text-sm sm:grid-cols-2">
            <p>Average loss: <strong>{money(analytics.average)}</strong></p><p>95% Value at Risk: <strong>{money(analytics.var95)}</strong></p>
            <p>95% Expected Shortfall: <strong>{money(analytics.tail)}</strong></p><p>Chance of losing over 10%: <strong>{percent(analytics.over10)}</strong></p>
          </div>
          <details className="border-t border-line px-5 text-sm"><summary className="flex min-h-11 items-center gap-2 font-medium"><ChevronDown size={15} /> Scenario paths and evidence</summary><ul className="divide-y divide-line pb-4">{impacts.map(i => <li key={i.id} className="py-2"><p className="font-semibold">Step {i.step} · {company(i.id).name} · −{percent(i.stress)}</p><p className="text-muted">{i.link ? `${depends(i.link)} · ${evidence(i.link)}` : 'Shock origin'}</p></li>)}</ul></details>
          <div className="border-t border-line p-5 text-sm text-muted">Fictional data. Models: Dependency propagation v0.1 and Monte Carlo v0.1. Estimates are not investment advice.</div>
        </section>
        <section className={`${card} order-1 xl:order-2`}><CardHead title="Export report" subtitle="Download the portfolio and scenario shown in the preview." /><div className="grid gap-3 px-5 pb-5">
          {portfolioPicker}
          <label className="grid gap-1 text-sm font-medium">File format<select className={control} value={format} disabled={exporting} onChange={e => { setFormat(e.target.value as ReportFormat); setExportStatus('') }}>{reportFormats.map(f => <option key={f} value={f}>{f} ({f === 'Excel' ? '.xlsx' : f === 'PDF' ? '.pdf' : '.csv'})</option>)}</select></label>
          <button className={primary} disabled={exporting} onClick={() => download()}><Download size={17} /> {exporting ? 'Preparing report…' : `Download ${format}`}</button>
          {exportStatus && <p className="text-sm text-muted" role="status">{exportStatus}</p>}
        </div><div className="border-t border-line bg-depth px-5 py-4 text-sm text-muted"><p className="font-semibold text-ink">Included in every format</p><ul className="mt-2 list-disc space-y-1 pl-5"><li>Portfolio value and holding-level estimates</li><li>Scenario paths and supporting mock evidence</li><li>Four Monte Carlo metrics and model names</li></ul></div></section>
        <section className={`${card} order-3 xl:col-span-2`}><CardHead title="Report history" subtitle="Up to 20 exports from this session. Removing an entry does not delete the downloaded file." />{exports.length ? <ul className="divide-y divide-line px-5 pb-4">{exports.map(item => <li key={item.id} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm"><div className="min-w-0"><strong className="wrap-anywhere">{item.name}</strong><p className="text-muted">{item.format} · {snapshotTime(item.date)}</p></div><div className="flex gap-2"><button className={secondary} disabled={exporting} onClick={() => download(item)}>Download again</button><button className={iconButton} aria-label={`Remove ${item.format} report for ${item.name} from history`} onClick={() => { setExports(items => items.filter(x => x.id !== item.id)); setExportStatus('Removed report from session history.') }}><X size={17} /></button></div></li>)}</ul> : <p className="px-5 pb-5 text-sm text-muted">No reports exported yet.</p>}</section>
      </div>}

      {(page === 'Settings' || settingsEntry) && <WorkspaceSettings key={page} page={settingsEntry?.name ?? 'Settings'} go={go} profile={profile} setProfile={name => { setProfile(name); setIdentity(item => item && { ...item, name }) }} email={identity?.email} workspaceDirty={workspaceDirty} exitSession={exitSession} dark={dark} toggleTheme={() => setDark(!dark)} format={format} setFormat={setFormat} alerts={alerts} enabled={enabledAlerts} toggleAlert={type => setEnabledAlerts(state => ({ ...state, [type]: !state[type] }))} seen={seen} markRead={ids => setSeen(items => [...new Set([...items, ...ids])])} openAlert={dashboardGo} clearChat={() => { setTurns([]); setQuestion(''); setHighlights([]) }} hasChat={turns.length > 0 || question.length > 0} openAssistant={openAssistant} />}
      <footer className="mt-7 flex flex-wrap items-center justify-between gap-x-3 gap-y-1 border-t border-line py-3 text-sm text-muted"><span className="flex items-center gap-2"><CircleHelp className="shrink-0" size={15} /> RippleRisk AI is designed for research and educational purposes. Predictions and simulations involve uncertainty and do not constitute financial advice.</span><a href="#landing" className="inline-flex min-h-11 items-center font-semibold text-primary hover:underline" onClick={e => { e.preventDefault(); go('Landing') }}>Back to landing <ArrowUpRight className="ml-1" size={15} /></a></footer>
    </main>

    <dialog ref={dialog} id="assistant-panel" aria-labelledby="assistant-title" className="fixed inset-y-0 right-0 left-auto m-0 h-dvh max-h-none w-full max-w-md border-l border-line bg-surface p-0 text-ink shadow-xl backdrop:bg-[#102a3a66]">
      <div className="flex h-full flex-col">
        <div className="flex items-center justify-between gap-3 border-b border-line p-4"><div><h2 id="assistant-title" className="flex items-center gap-2 text-xl font-semibold"><Sparkles size={19} className="text-primary" /> {exchangePortfolio ? 'Research Assistant' : 'AI Assistant'}</h2><p className="text-sm text-muted">{exchangePortfolio ? 'Local answers from saved portfolio and research data' : 'Demo answers with workspace sources'}</p></div><button autoFocus aria-label="Close assistant" className={iconButton} onClick={() => dialog.current?.close()}><X size={19} /></button></div>
        <div ref={transcript} className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4">
          <div className="rounded-lg bg-depth p-3 text-sm"><p className="font-semibold">Ask about this workspace</p><p className="mt-1 text-muted">{exchangePortfolio ? 'Ask about holdings, valuation, filings or the historical evaluation.' : 'I can explain the current portfolio, simulated risk, and how to read the demo’s results.'}</p></div>
          <div className="grid gap-2">{(exchangePortfolio ? ['Which holding has the largest weight?', ...prompts.slice(1)] : prompts).map(prompt => <button key={prompt} className={`${secondary} justify-between text-left`} onClick={() => ask(prompt)}>{prompt}<ArrowRight size={16} className="shrink-0 text-primary" /></button>)}</div>
          <div role="log" aria-label="Assistant conversation" className="space-y-5">{turns.map((answer, index) => <article key={index} className="space-y-3 text-sm">
            <p className="ml-5 rounded-lg bg-depth p-3 font-medium wrap-anywhere"><span className="sr-only">You asked: </span>{answer.question}</p><p className="whitespace-pre-line wrap-anywhere"><span className="sr-only">Assistant: </span>{answer.text.split(/(https:\/\/[^\s|]+)/g).map((piece, i) => /^https:\/\/(?:www\.)?(?:endurancegroup\.com|lumaxworld\.in|fiemindustries\.com|siam\.in|bajajauto\.com|heromotocorp\.com|royalenfield\.com\.au|stagecdn\.eicher\.in)\//i.test(piece) ? <a className="text-primary underline" key={i} href={piece} target="_blank" rel="noreferrer">Open source{piece.includes("#page=") ? " · page " + piece.split("#page=")[1] : ""}</a> : piece)}</p>
            <div className="rounded-lg border border-line px-3 pt-3"><p className="font-semibold">Sources</p><ul className="divide-y divide-line">{answer.sources.map(s => <li key={s.label}><a href={pageHash(s.page)} className="flex min-h-11 items-center justify-between gap-2 py-2 font-medium text-primary hover:underline" onClick={e => { e.preventDefault(); dialog.current?.close(); if (s.edge) { select(s.edge, 'edge'); openNetwork() } else go(s.page) }}>{s.label}<ArrowUpRight size={15} className="shrink-0" /></a></li>)}</ul></div>
            {!exchangePortfolio && !!answer.ids?.length && <button className={secondary} onClick={() => { const ids = answer.ids!; setHighlights(ids); select(ids[0], 'node'); dialog.current?.close(); openNetwork() }}><Network size={16} /> Highlight companies on the map</button>}
          </article>)}</div>
        </div>
        <form className="flex gap-2 border-t border-line p-4" onSubmit={e => { e.preventDefault(); ask(question) }}><input className={`${control} flex-1`} placeholder="Ask about your risk…" aria-label="Ask about your risk" value={question} maxLength={300} onChange={e => setQuestion(e.target.value)} required /><button type="submit" aria-label="Send question" className={primary}><Send size={17} /></button></form>
        {providerStatus?.local_model && <div className="px-4 pb-4 text-sm">
          <button type="button" className={secondary} disabled={!question.trim() || modelBusy} onClick={askLocalModel}>{modelBusy ? 'Waiting for local model…' : 'Ask local model'}</button>
          <p className="mt-2 text-muted">Sends your question and a portfolio summary to Ollama on this computer.</p>
        </div>}
      </div>
    </dialog>
  </Workspace>
}

function ComparisonCard({ label, snapshot, result }: { label: string; snapshot: RunSnapshot; result: ReturnType<typeof scenarioResults> }) {
  const { scenario, portfolio } = snapshot
  const ratio = result.before ? result.loss / result.before : 0
  return <article className="min-w-0 rounded-lg border border-line bg-depth p-3 text-sm">
    <Badge>{label}</Badge>
    <h3 className="mt-2 text-base font-semibold">{scenario.type} · {company(scenario.origin).name}</h3>
    <p className="mt-1 text-muted">{portfolioLabels[portfolio]} · {scenario.severity}% intensity · {scenario.duration} days · {scenario.depth ? `Depth ${scenario.depth}` : 'Direct only'}</p>
    <p className="mt-3 text-lg font-semibold text-risk">{money(result.loss)} loss <span className="text-sm">({percent(ratio)})</span></p>
    <div aria-hidden="true" className="my-2 h-2 overflow-hidden rounded-full bg-line"><div className="h-full rounded-full bg-risk" style={{ width: percent(ratio) }} /></div>
    <p className="text-muted">{money(result.before)} → {money(result.after)} · {result.affectedHoldings} affected {result.affectedHoldings === 1 ? 'holding' : 'holdings'}</p>
  </article>
}
