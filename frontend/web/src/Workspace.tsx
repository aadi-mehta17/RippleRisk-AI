import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Activity, ArrowRight, Bell, Bookmark, BriefcaseBusiness, ChartNoAxesCombined, ChevronDown, CircleHelp, Database, FileText, LayoutDashboard, ListFilter, Menu, Moon, Network, Newspaper, PanelLeftClose, PanelLeftOpen, Presentation, Search, Settings, Sparkles, Sun, Table2, UserRound, X, Zap } from 'lucide-react'
import { snapshotTime, type RiskAlert } from './Dashboard'
import { settingsPages, type SettingsPage } from './WorkspaceSettings'
import { secondary } from './dashboard-ui'
import { marketMode } from './market-api'
import { pct, quoteMoney, riskLevel, searchStocks, type Stock } from './market-service'

export type Page = 'Dashboard' | 'Companies' | 'Stock Details' | 'Stock Screener' | 'Sector Heatmap' | 'Market News' | 'Data Coverage' | 'Network' | 'Simulator' | 'Analytics' | 'My Portfolio' | 'Portfolio Analysis' | 'AI Risk Predictor' | 'Monte Carlo' | 'Watchlists' | 'Reports' | 'Settings' | 'Model Performance' | SettingsPage
const tools: [Page, string][] = [['Companies', 'Company Explorer'], ['Network', 'Network Explorer'], ['Simulator', 'Shock Simulator'], ['Analytics', 'Risk Analytics'], ['My Portfolio', 'My Investments'], ['Portfolio Analysis', 'Portfolio Analysis'], ['AI Risk Predictor', 'AI Risk Predictor'], ['Monte Carlo', 'Monte Carlo'], ['Model Performance', 'Model Performance'], ['Watchlists', 'Watchlists'], ['Reports', 'Risk Reports'], ['Settings', 'Settings'], ...settingsPages.map(({ name }): [Page, string] => [name, name]), ['Dashboard', 'Overview']]
const groups = [
  ['Overview', [['Dashboard', 'Dashboard', LayoutDashboard]]],
  ['Markets', [['Companies', 'Stock Explorer', Search], ['Stock Screener', 'Stock Screener', ListFilter], ['Sector Heatmap', 'Sector Heatmap', Table2], ['Market News', 'Market News', Newspaper]]],
  ['Investments', [['My Portfolio', 'My Portfolio', BriefcaseBusiness], ['Portfolio Analysis', 'Portfolio Analytics', ChartNoAxesCombined], ['Watchlists', 'Watchlists', Bookmark]]],
  ['Risk workbench', [['Network', 'Company Network', Network], ['Simulator', 'Shock Simulator', Zap], ['Analytics', 'Scenario Analytics', Activity], ['Monte Carlo', 'Monte Carlo', Activity], ['AI Risk Predictor', 'AI Risk Predictor', Sparkles]]],
  ['Research & reports', [['Reports', 'Risk Reports', FileText], ['Model Performance', 'Model Performance', ChartNoAxesCombined]]],
  ['Workspace', [['Data Coverage', 'Data Sources & Coverage', Database], ['Help', 'Help Center', CircleHelp], ['Settings', 'Settings', Settings], ['Profile', 'User Profile', UserRound]]],
] as const
export const pageHash = (page: string) => `#${page.toLowerCase().replaceAll(' ', '-')}`
export const marketPages = ['Stock Details', 'Stock Screener', 'Sector Heatmap', 'Market News', 'Data Coverage'] as const
const routeAliases: Record<string, Page> = { '#portfolio': 'My Portfolio', '#stock-explorer': 'Companies', '#company-network': 'Network', '#shock-simulator': 'Simulator', '#risk-analytics': 'Analytics', '#risk-reports': 'Reports' }
export const pageFromHash = (hash = window.location.hash): Page => {
  const route = hash.split('?')[0]
  return route.startsWith('#stock/') ? 'Stock Details' : route.startsWith('#news/') ? 'Market News' : routeAliases[route] ?? marketPages.find(p => pageHash(p) === route) ?? tools.find(([p]) => pageHash(p) === route)?.[0] ?? 'Dashboard'
}
const icon = 'relative grid size-11 shrink-0 place-items-center rounded-lg text-muted hover:bg-depth hover:text-ink'
const modal = 'fixed inset-0 m-auto max-h-[80dvh] w-[calc(100%-2rem)] max-w-lg overflow-y-auto rounded-xl border border-line bg-surface p-4 text-ink shadow-xl backdrop:bg-[#102a3a80] sm:p-5'
const pop = 'fixed inset-auto top-16 right-3 m-0 max-h-[75dvh] w-[calc(100%-1.5rem)] max-w-sm overflow-auto rounded-xl border border-line bg-surface p-4 text-ink shadow-xl backdrop:bg-black/20 sm:right-6'
const searchTools = new Map<Page, string>(tools)
groups.forEach(([, entries]) => entries.forEach(([p, label]) => searchTools.set(p, label)))

export function BrandMark({ size = 34 }: { size?: number }) {
  return <svg aria-hidden="true" viewBox="0 0 36 36" width={size} height={size} className="shrink-0 rounded-lg bg-aqua text-ocean"><g fill="none" stroke="currentColor" strokeWidth="1.45" strokeLinecap="round"><path d="M30 18c0 6.7-5.7 11.5-12.6 11.5S5.5 25.3 5.5 18 11 6.5 18 6.5c3.3 0 6.7 1.1 8.8 3.6M26.4 18.2c0 4.7-3.7 8-8.8 8s-8.5-3.5-8.5-8.3 3.7-8.2 8.8-8.2M22.3 18.1a4.5 4.5 0 1 1-4.5-4.5M18 18l9-8" /></g><circle cx="27" cy="10" r="2.2" fill="currentColor" /></svg>
}

function ReadingProgress({ page }: { page: Page }) {
  const [value, setValue] = useState(0)
  useEffect(() => {
    const update = () => {
      const range = document.documentElement.scrollHeight - window.innerHeight
      setValue(range <= 0 ? 100 : Math.min(100, Math.max(0, Math.round(window.scrollY / range * 100))))
    }
    const resize = new ResizeObserver(update)
    resize.observe(document.body)
    window.addEventListener('scroll', update, { passive: true })
    update()
    return () => { resize.disconnect(); window.removeEventListener('scroll', update) }
  }, [page])
  return <progress aria-label="Reading progress" value={value} max={100} className="absolute inset-x-0 bottom-0 block h-0.5 w-full appearance-none border-0 bg-line [&::-moz-progress-bar]:bg-primary [&::-webkit-progress-bar]:bg-line [&::-webkit-progress-value]:bg-primary" />
}

export default function Workspace({ marketSource, page, dark, toggleTheme, updated, unread, alerts, initials, profile, openAssistant, go, stocks, inspect, openAlert, children }: {
  marketSource?: string; page: Page; dark: boolean; toggleTheme: () => void; updated: Date; unread: number; alerts: RiskAlert[]; initials: string; profile: string; openAssistant: () => void; go: (p: Page) => void; stocks: Stock[]; inspect: (stock: Stock) => void; openAlert: (alert: RiskAlert) => void; children: ReactNode
}) {
  const [collapsed, setCollapsed] = useState(false)
  const [presentation, setPresentation] = useState(false)
  const [compact, setCompact] = useState(false)
  const [query, setQuery] = useState('')
  const [recent, setRecent] = useState<string[]>([])
  const search = useRef<HTMLDialogElement>(null)
  const drawer = useRef<HTMLDialogElement>(null)
  const bell = useRef<HTMLDialogElement>(null)
  const account = useRef<HTMLDialogElement>(null)
  function openSearch() { setQuery(''); search.current?.showModal() }
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && !document.querySelector('dialog[open]')) { e.preventDefault(); openSearch() }
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  }, [])
  function navigate(p: Page) { drawer.current?.close(); bell.current?.close(); account.current?.close(); go(p) }
  const t = query.trim().toLowerCase()
  const companies = t ? searchStocks(stocks, t).slice(0, 9) : recent.length ? recent.flatMap(id => { const stock = stocks.find(s => s.id === id); return stock ? [stock] : [] }) : stocks.slice(0, 4)
  const matchedTools = [...searchTools].filter(([p, name]) => `${p} ${name}`.toLowerCase().includes(t)).slice(0, t ? 8 : 4)
  const commands = [
    { label: 'Add holding', action: () => navigate('My Portfolio') },
    { label: 'Set up a simulation', action: () => navigate('Simulator') },
    { label: 'Open AI Assistant', action: openAssistant },
    { label: dark ? 'Switch to light mode' : 'Switch to dark mode', action: toggleTheme },
    { label: compact ? 'Use comfortable table density' : 'Use compact table density', action: () => setCompact(v => !v) },
    { label: presentation ? 'Exit presentation mode' : 'Enter presentation mode', action: () => setPresentation(v => !v) },
  ].filter(command => !t || command.label.toLowerCase().includes(t))
  const execute = (action: () => void) => { search.current?.close(); account.current?.close(); action() }
  function chooseStock(stock: Stock) { search.current?.close(); setRecent(list => [stock.id, ...list.filter(id => id !== stock.id)].slice(0, 5)); inspect(stock) }
  const clock = new Intl.DateTimeFormat('en-IN', { timeZone: 'Asia/Kolkata', weekday: 'short', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(updated)
  const minutes = Number(clock.find(p => p.type === 'hour')?.value) * 60 + Number(clock.find(p => p.type === 'minute')?.value)
  const open = !['Sat', 'Sun'].includes(clock.find(p => p.type === 'weekday')?.value ?? '') && minutes >= 555 && minutes < 930
  const marketStatus = marketSource ? 'NSE / BSE' : `NSE/BSE hours: ${open ? 'open' : 'closed'}`
  const accountPage = ['Settings', 'Profile', 'Preferences', 'Notifications', 'Privacy'].includes(page)
  const source = accountPage ? 'Account settings' : marketMode === 'demo' ? 'Demo data' : 'Catalog mode'
  const navItems = (narrow: boolean) => <nav aria-label="Main navigation" className="grid gap-3">
    {groups.map(([group, entries], index) => <div key={group} className={`grid ${index > 0 ? 'border-t border-white/12 pt-2' : ''}`}>
      {!narrow && index > 0 && <p className="px-2.5 pb-1 text-sm font-medium text-mist">{group}</p>}
      {entries.map(([target, label, Icon]) => {
        const active = page === target || (target === 'Companies' && page === 'Stock Details') || (target === 'Settings' && !['Profile','Help','Data Sources'].includes(page) && settingsPages.some(item => item.name === page)) || (target === 'Data Coverage' && page === 'Data Sources')
        return <a key={target} href={pageHash(target)} title={label} aria-label={label} aria-current={active ? 'page' : undefined} onClick={e => { if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return; e.preventDefault(); navigate(target) }} className={`relative flex min-h-11 items-center gap-2.5 rounded-md px-2.5 text-sm ${narrow ? 'justify-center' : ''} ${active ? 'bg-ocean-raised font-semibold text-aqua before:absolute before:inset-y-2 before:left-0 before:w-0.5 before:rounded-full before:bg-aqua' : 'font-medium text-foam hover:bg-white/10 hover:text-white'}`}><Icon size={17} className="shrink-0" />{!narrow && label}</a>
      })}
    </div>)}
  </nav>
  const close = (ref: typeof search, name: string, autoFocus = false) => <button autoFocus={autoFocus} aria-label={`Close ${name}`} className={icon} onClick={() => ref.current?.close()}><X size={19} /></button>
  return <div data-density={compact ? 'compact' : 'comfortable'} className="min-h-dvh bg-page text-ink lg:flex">
    <a href="#workspace-content" onClick={e => { e.preventDefault(); document.getElementById('workspace-content')?.focus() }} className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded-md focus:bg-surface focus:p-3 focus:text-ink">Skip to content</a>
    <aside className={`sticky top-0 hidden h-dvh shrink-0 flex-col border-r border-white/12 bg-sidebar text-foam ${presentation ? '' : 'lg:flex'} ${collapsed ? 'w-[68px]' : 'w-[208px] xl:w-[224px]'}`}>
      <a href="#dashboard" onClick={e => { e.preventDefault(); navigate('Dashboard') }} aria-label="RippleRisk AI dashboard" className={`flex min-h-[68px] items-center gap-2.5 border-b border-white/12 ${collapsed ? 'justify-center' : 'px-4'}`}><BrandMark />{!collapsed && <span className="font-heading whitespace-nowrap text-lg font-semibold tracking-tight">RippleRisk <span className="text-aqua">AI</span></span>}</a>
      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-2 py-3 xl:px-3">{navItems(collapsed)}</div>
      <div className="border-t border-white/12 p-2 xl:p-3"><button className={`flex min-h-11 w-full items-center gap-2 rounded-md px-2 text-sm font-medium text-[#c9ddd1] hover:bg-white/10 ${collapsed ? 'justify-center' : ''}`} title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} aria-expanded={!collapsed} onClick={() => setCollapsed(!collapsed)}>{collapsed ? <PanelLeftOpen size={18} /> : <><PanelLeftClose size={18} /> Collapse sidebar</>}</button></div>
    </aside>
    <div className="min-w-0 flex-1">
      <header className="sticky top-0 z-20 border-b border-line bg-surface">
        <div className="mx-auto flex min-h-[67px] max-w-[1680px] flex-wrap items-center justify-between gap-x-2 gap-y-2 px-2 py-2 sm:flex-nowrap sm:gap-x-3 sm:px-5">
          <div className={`flex min-w-0 shrink-0 items-center gap-1 sm:gap-3 ${presentation ? '' : 'lg:max-2xl:hidden'}`}>
            <button className={`${icon} ${presentation ? '' : 'lg:hidden'}`} aria-controls="mobile-navigation" aria-haspopup="dialog" aria-label="Open navigation" onClick={() => drawer.current?.showModal()}><Menu size={20} /></button>
            <a href="#dashboard" onClick={e => { e.preventDefault(); navigate('Dashboard') }} className="hidden min-h-11 min-w-11 items-center justify-center font-semibold tracking-tight min-[360px]:flex lg:hidden" aria-label="RippleRisk AI dashboard"><BrandMark size={30} /><span className="ml-2 hidden min-[490px]:inline">RippleRisk <span className="text-primary">AI</span></span></a>
            <span className="hidden max-w-40 truncate text-sm font-semibold 2xl:inline">{page === 'Stock Details' ? 'Stock research' : searchTools.get(page)}</span>
          </div>
            <button
              type="button"
              className="group order-last flex h-11 min-w-0 basis-full items-center gap-2.5 rounded-xl border border-line bg-depth px-2 text-left shadow-sm transition-colors hover:border-primary/40 hover:bg-selected focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 motion-reduce:transition-none sm:order-none sm:flex-1 sm:pr-2.5"
              aria-label="Search stocks, pages and tools"
              aria-haspopup="dialog"
              aria-controls="workspace-search-dialog"
              aria-keyshortcuts="Control+K Meta+K"
              onClick={openSearch}
            >
              <span className="grid size-8 shrink-0 place-items-center rounded-lg bg-selected text-primary group-hover:bg-surface">
                <Search size={17} aria-hidden="true" />
              </span>
              <span className="min-w-0 flex-1 truncate text-sm font-medium text-muted group-hover:text-ink">Search stocks, pages, tools</span>
              <kbd aria-hidden="true" className="hidden shrink-0 rounded-md border border-line bg-surface px-1.5 py-0.5 font-mono text-xs text-muted xl:block">Ctrl K</kbd>
            </button>
          <div className="flex shrink-0 items-center gap-0.5 sm:gap-2">
            {presentation ? <button className={`${secondary} px-2`} onClick={() => setPresentation(false)} aria-label="Exit presentation mode"><Presentation size={16} /><span className="hidden sm:inline">Exit presentation</span></button> : <div title="Indicative market hours in IST; holidays not checked. No live feed." className="mr-1 hidden min-w-0 text-right text-sm text-muted xl:block"><p className="font-medium"><span className={`mr-1 inline-block size-2 rounded-full ${!marketSource && open ? 'bg-gain' : 'bg-muted'}`} />{marketStatus}</p><p>{marketSource ?? `${source} · ${snapshotTime(updated)}`}</p></div>}
            <button className={`${secondary} min-w-11 px-2 text-ai`} aria-label="Open AI Assistant" aria-haspopup="dialog" aria-controls="assistant-panel" title="AI Assistant" onClick={openAssistant}><Sparkles className="shrink-0" size={17} /><span className="hidden lg:inline">AI Assistant</span></button>
            <button className={icon} title="Notifications" aria-haspopup="dialog" aria-label={`Notifications${unread ? `, ${unread} unread` : ''}`} onClick={() => bell.current?.showModal()}><Bell size={19} />{unread > 0 && <span className="absolute right-1.5 top-1.5 grid size-4 place-items-center rounded-full bg-button text-xs leading-none text-white">{unread}</span>}</button>
            <button className={icon} title={dark ? 'Use light mode' : 'Use dark mode'} aria-label={dark ? 'Use light mode' : 'Use dark mode'} onClick={toggleTheme}>{dark ? <Sun size={19} /> : <Moon size={19} />}</button>
            <button aria-label="Profile menu" aria-haspopup="dialog" className="flex min-h-11 min-w-11 items-center justify-center gap-1 rounded-lg px-1.5 text-muted hover:bg-depth" onClick={() => account.current?.showModal()}><span aria-hidden="true" className="grid size-8 place-items-center rounded-full bg-selected text-sm font-semibold text-primary">{initials}</span><ChevronDown className="hidden sm:block" size={14} /></button>
          </div>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-0.5 border-t border-line bg-depth px-4 py-1.5 text-sm text-muted sm:px-5 xl:hidden"><span className="inline-flex items-center gap-1.5"><span className={`size-1.5 rounded-full ${!marketSource && open ? 'bg-gain' : 'bg-muted'}`} /> {marketStatus}</span><span>{marketSource ?? `${source} · ${snapshotTime(updated)}`}</span></div>
        {(page === 'Reports' || page === 'Help') && <ReadingProgress page={page} />}
      </header>
      {children}
    </div>
    <dialog id="workspace-search-dialog" ref={search} aria-labelledby="workspace-search" className={`${modal} max-w-xl shadow-2xl`}>
      <div className="mb-3 flex items-center justify-between gap-2"><h2 id="workspace-search" className="text-xl font-semibold">Search RippleRisk</h2>{close(search, 'search')}</div>
      <form onSubmit={e => { e.preventDefault(); if (!t) return; if (companies.length) chooseStock(companies[0]); else if (matchedTools.length) execute(() => navigate(matchedTools[0][0])); else if (commands.length) execute(commands[0].action) }}><label className="flex min-h-12 items-center gap-3 rounded-xl border border-line bg-depth px-3 text-sm focus-within:border-primary focus-within:ring-2 focus-within:ring-primary/20"><Search size={18} aria-hidden="true" className="shrink-0 text-primary" /><input autoFocus type="search" aria-label="Search companies, pages and actions" aria-describedby="search-hint" value={query} onChange={e => setQuery(e.target.value)} placeholder="Company name, ticker, page or action" className="min-w-0 flex-1 bg-transparent outline-none placeholder:text-muted" /></label><p id="search-hint" className="mt-2 text-sm text-muted">Enter opens the first match. Tab moves between results.</p></form>
      {!companies.length && !matchedTools.length && !commands.length && <p role="status" className="py-4 text-sm text-muted">No matches. Try a ticker, page name, or action.</p>}
      {companies.length > 0 && <div className="mt-4"><h3 className="text-sm font-semibold text-muted">{!t && recent.length ? 'Recent securities' : 'Companies'}</h3>{companies.map(c => <button key={c.id} className="flex min-h-11 w-full items-center justify-between gap-2 border-b border-line py-2 text-left text-sm hover:bg-depth" onClick={() => chooseStock(c)}><span><strong className="block">{c.name}</strong><span className="text-muted">{c.symbol} · {c.sector}</span></span><span className="text-right"><strong className="block">{c.price === null ? 'No price' : quoteMoney(c.price)}</strong><span className="text-muted">{c.move === null ? '—' : pct(c.move)} · {c.risk === null ? 'Risk unavailable' : riskLevel(c.risk)}</span></span></button>)}</div>}
      {matchedTools.length > 0 && <div className="mt-4"><h3 className="text-sm font-semibold text-muted">Pages</h3>{matchedTools.map(([p, label]) => <button key={p} className="flex min-h-11 w-full items-center justify-between gap-2 border-b border-line text-left text-sm hover:text-primary" onClick={() => execute(() => navigate(p))}>{label}<ArrowRight size={15} /></button>)}</div>}
      {commands.length > 0 && <div className="mt-4"><h3 className="text-sm font-semibold text-muted">Actions</h3>{commands.map(cmd => <button key={cmd.label} className="flex min-h-11 w-full items-center justify-between gap-2 border-b border-line text-left text-sm hover:text-primary" onClick={() => execute(cmd.action)}>{cmd.label}<ArrowRight size={15} /></button>)}</div>}
    </dialog>
    <dialog id="mobile-navigation" ref={drawer} aria-labelledby="drawer-title" className="fixed inset-y-0 left-0 m-0 h-dvh max-h-none w-[min(300px,90vw)] max-w-none overflow-auto overscroll-contain border-r border-white/12 bg-sidebar p-3 text-[#ecf4ee] backdrop:bg-black/55"><div className="sticky -top-3 z-10 mb-2 flex items-center justify-between gap-2 border-b border-white/12 bg-sidebar py-2"><div className="flex items-center gap-2 font-semibold" id="drawer-title"><BrandMark /> RippleRisk AI</div><button autoFocus aria-label="Close navigation" className="grid size-11 place-items-center rounded-md hover:bg-white/10" onClick={() => drawer.current?.close()}><X size={19} /></button></div>{navItems(false)}</dialog>
    <dialog ref={bell} aria-labelledby="notification-menu" className={pop}><div className="flex items-center justify-between"><h2 id="notification-menu" className="font-semibold">Notifications</h2>{close(bell,'notifications',true)}</div>{alerts.length ? <ul className="divide-y divide-line">{alerts.map(alert => <li key={alert.id ?? alert.title}><button className="flex min-h-11 w-full items-center justify-between gap-2 py-2 text-left text-sm hover:text-primary" onClick={() => { bell.current?.close(); openAlert(alert) }}><span><strong className="block">{alert.title}</strong><span className="text-muted">{alert.detail}</span></span><ArrowRight size={16} className="shrink-0" /></button></li>)}</ul> : <p className="py-3 text-sm text-muted">No alerts in your inbox.</p>}<button className={`${secondary} mt-3`} onClick={() => navigate('Notifications')}>Open inbox</button></dialog>
    <dialog ref={account} aria-labelledby="account-menu" className={pop}><div className="flex items-center justify-between gap-2"><h2 id="account-menu" className="font-semibold wrap-anywhere">{profile}</h2>{close(account,'profile menu',true)}</div><p className="mb-2 text-sm text-muted">Session-only profile</p>{(['Profile','Preferences','Privacy'] as const).map(p => <button key={p} className="flex min-h-11 w-full items-center justify-between border-t border-line text-sm hover:text-primary" onClick={() => navigate(p)}>{p}<ArrowRight size={15} /></button>)}<button className="flex min-h-11 w-full items-center justify-between border-t border-line text-sm" aria-pressed={compact} onClick={() => setCompact(v => !v)}>Compact tables<span className="text-muted">{compact ? 'On' : 'Off'}</span></button><button className="flex min-h-11 w-full items-center justify-between border-t border-line text-sm" aria-pressed={presentation} onClick={() => execute(() => setPresentation(v => !v))}>Presentation mode<span className="text-muted">{presentation ? 'On' : 'Off'}</span></button></dialog>
  </div>
}
