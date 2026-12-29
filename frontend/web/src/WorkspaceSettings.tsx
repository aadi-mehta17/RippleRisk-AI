import { request, useData } from './local'
import { useEffect, useState } from 'react'
import { ArrowLeft, ArrowRight, Bell, BookOpen, CircleHelp, Database, Info, Settings, ShieldCheck, TriangleAlert, UserRound } from 'lucide-react'
import type { RiskAlert } from './Dashboard'
import type { Page } from './Workspace'
import { Badge, CardHead, card, control, primary, secondary } from './dashboard-ui'

export const settingsPages = [
  { name: 'Profile', icon: UserRound, description: 'Edit your account display name.' },
  { name: 'Preferences', icon: Settings, description: 'Choose a theme and a default report format.' },
  { name: 'Notifications', icon: Bell, description: 'Review alerts and choose which types appear in your inbox.' },
  { name: 'Privacy', icon: ShieldCheck, description: 'See what stays in this session and clear the assistant conversation.' },
  { name: 'Data Sources', icon: Database, description: 'Check where portfolio, network, and evaluation data come from.' },
  { name: 'Help', icon: CircleHelp, description: 'Find quick steps for common workspace tasks.' },
  { name: 'Glossary', icon: BookOpen, description: 'Look up terms used across reports and risk models.' },
  { name: 'Disclaimer', icon: TriangleAlert, description: 'Understand what the estimates can and cannot tell you.' },
  { name: 'About', icon: Info, description: 'Learn what RippleRisk AI is designed to demonstrate.' },
] as const

export type SettingsPage = typeof settingsPages[number]['name']
export const alertId = (alert: RiskAlert) => alert.id ?? `${alert.title}: ${alert.detail}`
export const reportFormats = ['PDF', 'CSV', 'Excel'] as const
export type ReportFormat = typeof reportFormats[number]
export const dataSources = [
  ['Portfolio and pricing', 'Saved exchange data · Separate demo examples', 'Exchange portfolios use recorded NSE/BSE closes with source dates, not live prices. Optional broker snapshots require a configured provider and do not replace saved portfolio valuations. Fictional demo portfolios use synthetic prices. Use Save workspace to persist signed-in holdings.', 'My Portfolio'],
  ['Company relationships', 'Source-linked disclosures · Illustrative demo graph', 'The exchange network contains selected relationships backed by filing links. It is not a complete supply chain. The separate demo graph uses fictional companies and assumed relationships; its verification labels refer only to that demo dataset.', 'Network'],
  ['Scenario estimates', 'Historical research · Assumption-based simulations', 'Exchange analysis uses the saved historical research and recorded portfolio values. Demo propagation and Monte Carlo use explicit assumptions and synthetic outcomes. Estimated exposure is not a verified future loss or evidence of causation.', 'Analytics'],
  ['Model evaluation', 'Retrospective experiments · Separate illustrative metrics', 'Model Performance includes historical supplier and directed-GNN experiments. The GNN has not beaten the historical-rate baseline. Example metrics for fictional model versions remain illustrative. Independent future outcomes and broad predictive accuracy are not established.', 'Model Performance'],
] as const
const glossary = [
  ['Calibration', 'How closely predicted probabilities match observed frequencies. If a group receives 60% probabilities and 60% of that group experiences the event, that group is well calibrated.'],
  ['Confusion matrix', 'Counts of correct and incorrect predictions for each actual outcome at a specified threshold.'],
  ['Expected Shortfall (95%)', 'The average loss in the worst 5% of simulated outcomes.'],
  ['Exposure', 'The amount at risk, either directly or through a relationship with another company.'],
  ['F1 score', 'The harmonic mean of precision and recall. It is high only when both are high.'],
  ['PR-AUC', 'The area under the precision–recall curve, which summarizes how well scores rank positive cases across thresholds.'],
  ['Precision', 'Of all cases predicted positive, the share that actually were positive.'],
  ['Recall', 'Of all actual positive cases, the share the model identified.'],
  ['Value at Risk (95%)', 'The loss threshold exceeded in roughly 5% of simulated outcomes. It is not a maximum possible loss.'],
] as const

type Props = {
  page: 'Settings' | SettingsPage; go: (page: Page) => void; profile: string; setProfile: (value: string) => void; email?: string; workspaceDirty?: boolean; exitSession: () => void
  dark: boolean; toggleTheme: () => void; format: ReportFormat; setFormat: (format: ReportFormat) => void
  alerts: RiskAlert[]; enabled: Record<RiskAlert['type'], boolean>; toggleAlert: (type: RiskAlert['type']) => void
  seen: string[]; markRead: (ids: string[]) => void; openAlert: (area: RiskAlert['area']) => void
  clearChat: () => void; hasChat: boolean; openAssistant: () => void
}

function DeliverySettings({ profile, dirty }: { profile: boolean; dirty?: boolean }) {
  const info = useData<{ verified: boolean; email_alerts: boolean; mail_configured: boolean; google_configured: boolean; google_linked: boolean }>('auth/delivery')
  const [enabled, setEnabled] = useState<boolean | null>(null)
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    const result = new URLSearchParams(window.location.hash.split('?')[1]).get('google_link')
    if (!profile || !result) return
    setNotice(result === 'success' ? 'Google account connected.' : 'Google linking failed. Select the Google account that matches your RippleRisk email.')
    const timer = window.setTimeout(() => setNotice(''), 6000)
    return () => window.clearTimeout(timer)
  }, [profile])
  async function connectGoogle() {
    setBusy(true); setNotice('')
    try {
      const result = await request<{url: string}>('auth/google/link', {})
      window.location.assign(result.url)
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Unable to connect Google.')
      setBusy(false)
    }
  }
  async function change(next?: boolean) {
    setBusy(true)
    setNotice('')
    try {
      if (next === undefined) {
        await request('auth/verification', {})
        setNotice('Verification requested. Check your email.')
      } else {
        await request('auth/email-alerts', { enabled: next }, 'PUT')
        setEnabled(next)
        setNotice(next ? 'Email alerts enabled for saved watchlist thresholds.' : 'Email alerts turned off.')
      }
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Unable to update delivery.')
    } finally { setBusy(false) }
  }
  if (!info.data) return <p className="p-5 text-sm text-muted">{info.error || 'Loading delivery settings…'}</p>
  return <section className={card}>
    <CardHead title="Email and recovery" subtitle={info.data.verified ? 'Email verified' : 'Verify your email to enable password recovery and email alerts'} />
    <div className="grid justify-items-start gap-3 px-5 pb-5 text-sm">
      {!info.data.mail_configured && <p>SMTP delivery is unavailable on this installation.</p>}
      {profile && !info.data.google_configured && <p>Google sign-in is not configured on this installation. Use your email and password to sign in.</p>}
      {!info.data.verified && <button className={secondary} disabled={busy || !info.data.mail_configured} onClick={() => change()}>Send verification link</button>}
      {info.data.verified && <label className="flex items-center gap-2">
        <input type="checkbox" className="accent-primary" checked={enabled ?? info.data.email_alerts}
          disabled={busy || (!info.data.mail_configured && !(enabled ?? info.data.email_alerts))} onChange={e => change(e.target.checked)} />
        Email me when a saved watchlist threshold is met
      </label>}
      {notice && <p role="status">{notice}</p>}
      {profile && info.data.google_configured && <div className="grid gap-2 border-t border-line pt-3"><h3 className="font-semibold">Google Sign-In</h3>{info.data.google_linked ? <p className="text-gain">Google account connected</p> : <><p>Connect the Google account with your existing RippleRisk email.</p><button className={secondary} disabled={busy || dirty} onClick={connectGoogle}>Connect Google account</button>{dirty && <p className="text-muted">Save your workspace before connecting.</p>}</>}</div>}
    </div>
  </section>
}

export default function WorkspaceSettings(p: Props) {
  const [name, setName] = useState(p.profile)
  const [notice, setNotice] = useState('')
  useEffect(() => {
    if (!notice.startsWith('Display name updated')) return
    if (p.email && !p.workspaceDirty) {
      setNotice('')
      return
    }
    const timer = window.setTimeout(() => setNotice(''), 4000)
    return () => window.clearTimeout(timer)
  }, [notice, p.email, p.workspaceDirty])

  const [term, setTerm] = useState('')
  const pageLink = (page: Page, label: string) => <a href={`#${page.toLowerCase().replaceAll(' ', '-')}`} className={secondary} onClick={e => { e.preventDefault(); p.go(page) }}>{label}<ArrowRight size={15} /></a>
  if (p.page === 'Settings') return <nav aria-label="Workspace settings" className="grid max-w-5xl gap-4 md:grid-cols-3">
    {([['Personal settings', ['Profile', 'Preferences', 'Notifications']], ['Data and privacy', ['Privacy', 'Data Sources', 'Disclaimer']], ['Product resources', ['Help', 'Glossary', 'About']]] as const).map(([group, names]) => <section key={group} className={card}>
      <CardHead title={group} />
      <div className="divide-y divide-line border-t border-line">{settingsPages.filter(({ name }) => (names as readonly string[]).includes(name)).map(({ name, icon: Icon, description }) => <a key={name} href={`#${name.toLowerCase().replaceAll(' ', '-')}`} onClick={e => { e.preventDefault(); p.go(name) }} className="flex min-h-11 items-start gap-3 px-4 py-3 hover:bg-depth sm:px-5"><Icon size={17} className="mt-0.5 shrink-0 text-primary" /><span className="min-w-0 flex-1"><strong className="block text-sm">{name}</strong><span className="mt-0.5 block text-sm text-muted">{description}</span></span><ArrowRight className="mt-0.5 shrink-0 text-primary" size={15} /></a>)}</div>
    </section>)}
  </nav>

  const visibleAlerts = p.alerts.filter(a => p.enabled[a.type])
  const unread = visibleAlerts.filter(a => !p.seen.includes(alertId(a)))
  const matchingTerms = glossary.filter(([label, value]) => `${label} ${value}`.toLowerCase().includes(term.trim().toLowerCase()))
  return <div className="grid max-w-5xl gap-4">
    <div><a href="#settings" className={secondary} onClick={e => { e.preventDefault(); p.go('Settings') }}><ArrowLeft size={16} /> All settings</a></div>
    {p.page === 'Profile' && <section className={card}><CardHead title="Profile" subtitle={p.email ? 'Your local account and display name' : 'Temporary demo session'} /><form className="grid max-w-md gap-3 px-5 pb-5" onSubmit={e => { e.preventDefault(); if (!name.trim()) return setNotice('Enter a display name.'); p.setProfile(name.trim()); setName(name.trim()); setNotice(p.email ? 'Display name updated. Use Save workspace to keep changes.' : 'Display name updated for this session.') }}>
      <label className="grid gap-1 text-sm font-medium">Display name<input className={control} required maxLength={40} value={name} onChange={e => { setName(e.target.value); setNotice('') }} /></label>
      {p.email && <p className="text-sm text-muted wrap-anywhere">Email <strong className="text-ink">{p.email}</strong></p>}
      <div><button className={primary} disabled={!name.trim() || name.trim() === p.profile}>Save profile</button></div><p className="text-sm text-muted" role="status">{notice}</p></form><div className="flex flex-wrap items-center justify-between gap-3 border-t border-line px-5 py-4"><p className="text-sm text-muted">{p.email ? 'Save your workspace before signing out.' : 'You’re exploring with the sample workspace.'}</p><button className={secondary} onClick={p.exitSession}>{p.email ? 'Sign out' : 'Exit demo'}</button></div></section>}
    {p.page === 'Preferences' && <section className={card}><CardHead title="Workspace defaults" subtitle={p.email ? 'Changes apply immediately. Use Save workspace to keep them.' : 'Changes apply for this session.'} /><div className="grid gap-4 px-5 pb-5 sm:grid-cols-2">
      <label className="grid gap-1 text-sm font-medium">Appearance<select className={control} value={p.dark ? 'dark' : 'light'} onChange={e => { if ((e.target.value === 'dark') !== p.dark) p.toggleTheme() }}><option value="light">Light</option><option value="dark">Dark</option></select></label>
      <label className="grid gap-1 text-sm font-medium">Default report format<select className={control} value={p.format} onChange={e => p.setFormat(e.target.value as ReportFormat)}>{reportFormats.map(format => <option key={format}>{format}</option>)}</select></label></div></section>}
    {p.page === 'Notifications' && <div className="grid items-start gap-4 xl:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
      <section className={card}><CardHead title="Workspace inbox" subtitle={`${unread.length} unread · In-app alerts only`}><button className={secondary} disabled={!unread.length} onClick={() => p.markRead(unread.map(alertId))}>Mark all as read</button></CardHead>
        <ul className="divide-y divide-line px-5 pb-4">{visibleAlerts.map(a => <li key={alertId(a)}><button className="flex min-h-11 w-full items-center justify-between gap-3 py-3 text-left text-sm hover:text-primary" onClick={() => { p.markRead([alertId(a)]); p.openAlert(a.area) }}><span><strong className="block">{a.title}</strong><span className="text-muted">{a.detail}</span></span><span className="flex shrink-0 items-center gap-2">{!p.seen.includes(alertId(a)) && <Badge>New</Badge>}<ArrowRight size={16} /></span></button></li>)}</ul>
        {!visibleAlerts.length && <p className="px-5 pb-5 text-sm text-muted">No alerts match your current preferences.</p>}
      </section>
      <section className={card}><CardHead title="Alert preferences" subtitle="These choices affect the inbox and bell badge, not dashboard risk indicators." /><div className="divide-y divide-line px-5 pb-4">{([['high', 'Scenario exposure'], ['watch', 'Holding concentration and price thresholds'], ['info', 'Evidence to review']] as const).map(([type, label]) => <label key={type} className="flex min-h-11 cursor-pointer items-center justify-between gap-3 text-sm">{label}<input className="size-4 accent-primary" type="checkbox" checked={p.enabled[type]} onChange={() => p.toggleAlert(type)} /></label>)}</div></section>
    </div>}
    {p.email && (p.page === 'Profile' || p.page === 'Notifications') && <DeliverySettings profile={p.page === 'Profile'} dirty={p.workspaceDirty} />}
    {p.page === 'Privacy' && <section className={card}><CardHead title="Workspace data" subtitle={p.email ? 'Saved account data stays in the local database' : 'Guest sessions are temporary'} /><div className="space-y-3 px-5 pb-5 text-sm text-muted"><p>Use Save workspace to keep signed-in profile details, holdings, watchlists and preferences. Assistant conversations are held in memory. Downloaded reports remain on your device.</p><p>Avoid entering sensitive personal or investment information.</p><button className={secondary} disabled={!p.hasChat} onClick={() => { p.clearChat(); setNotice('Assistant conversation cleared.') }}>Clear assistant conversation</button><p role="status">{notice}</p></div></section>}
    {p.page === 'Data Sources' && <div className="grid gap-4 sm:grid-cols-2">{dataSources.map(([title, source, description, page]) => <section key={title} className={card}><CardHead title={title} /><div className="space-y-3 px-5 pb-5 text-sm"><Badge>{source}</Badge><p className="text-muted">{description}</p>{pageLink(page, 'Open related view')}</div></section>)}</div>}
    {p.page === 'Help' && <section className={card}><CardHead title="Quick guides" subtitle="Start with one of these common tasks." /><div className="divide-y divide-line px-5 pb-4">
      {([['Run a scenario', 'Choose a starting company, shock type, and intensity. Run the simulation and step through affected companies.', 'Simulator'], ['Export a report', 'Review the scenario and portfolio in Risk Reports, then pick PDF, CSV, or Excel.', 'Reports'], ['Read model metrics', 'Select an example version and compare its precision, recall, and calibration against the other version.', 'Model Performance']] as const).map(([title, detail, page]) => <details key={title}><summary className="flex min-h-11 items-center font-semibold">{title}</summary><p className="mb-3 text-sm text-muted">{detail}</p><div className="pb-3">{pageLink(page, 'Open guide’s workspace')}</div></details>)}
      <div className="pt-3"><button className={secondary} onClick={p.openAssistant}>Open AI Assistant <ArrowRight size={15} /></button></div>
    </div></section>}
    {p.page === 'Glossary' && <section className={card}><CardHead title="Risk and modelling terms" /><div className="px-5 pb-5"><label className="grid max-w-sm gap-1 text-sm font-medium">Filter glossary<input className={control} type="search" value={term} onChange={e => setTerm(e.target.value)} placeholder="e.g. calibration" /></label><dl className="mt-3 divide-y divide-line">{matchingTerms.map(([label, value]) => <div className="py-3 text-sm" key={label}><dt className="font-semibold">{label}</dt><dd className="mt-1 text-muted">{value}</dd></div>)}</dl>{!matchingTerms.length && <p className="py-3 text-sm text-muted" role="status">No matching terms.</p>}</div></section>}
    {p.page === 'Disclaimer' && <section className={card}><CardHead title="Illustration only"><Badge tone="amber">Not investment advice</Badge></CardHead><div className="space-y-3 px-5 pb-5 text-sm text-muted"><p>Market pages use saved exchange records. Demo portfolios and example scenarios use illustrative values, while disclosed relationships link to source documents.</p><p>Estimates depend on assumptions and are not validated forecasts. Do not use them to make trading, lending, or investment decisions.</p>{pageLink('Data Sources', 'Review data sources')}</div></section>}
    {p.page === 'About' && <section className={card}><CardHead title="RippleRisk AI" subtitle="A portfolio risk and dependency-mapping demo." /><div className="space-y-3 px-5 pb-5 text-sm text-muted"><p>Explore how a fictional company shock can spread through a network of suppliers, lenders, and customers. Use scenario analysis, reports, and the source-linked assistant to trace the results.</p><div className="flex flex-wrap gap-2">{pageLink('Help', 'Get started')}{pageLink('Disclaimer', 'Read disclaimer')}</div></div></section>}
  </div>
}
