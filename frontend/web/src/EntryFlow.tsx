import { useEffect, useRef, useState, type FormEvent, type ReactNode, type Ref } from 'react'
import { ArrowLeft, ArrowRight, ArrowUpRight, BriefcaseBusiness, Check, Download, Eye, EyeOff, FileSpreadsheet, LockKeyhole, Moon, Network, ShieldCheck, Sun, Upload, Waves, Zap } from 'lucide-react'
import { Badge, card, control, eyebrowStyle, iconButton, pageTitle, primary, secondary } from './dashboard-ui'
import { readPortfolioCsv } from './portfolio-models'
import { company, mockPortfolio, money, type Holding } from './risk-service'
import { BrandMark } from './Workspace'
import { samplePortfolioCsv } from './demo-workspace'
import { request, useData } from './local'

export const entryRoutes = ['Landing', 'Sign Up', 'Login', 'Onboarding'] as const
export type EntryRoute = typeof entryRoutes[number]
export const isEntryRoute = (route: string): route is EntryRoute => (entryRoutes as readonly string[]).includes(route)
export type DemoIdentity = { name: string; email: string }
export type PortfolioSetup = { name: string; holdings: Holding[]; method: 'sample' | 'csv' | 'empty' }

const benefits = [
  { title: 'Map company ties', text: 'See which suppliers, customers, and lenders connect to your holdings.', icon: Network },
  { title: 'Run a shock scenario', text: 'Follow the ripple from one company through the network and into your portfolio.', icon: Zap },
  { title: 'Explain and share risk', text: 'Ask the assistant for sources or export a report you can review later.', icon: FileSpreadsheet },
]
const kicker = eyebrowStyle
const shell = 'mx-auto w-full max-w-7xl px-4 sm:px-8'
const label = 'grid min-w-0 gap-1.5 text-sm font-semibold'

type Props = {
  route: EntryRoute; dark: boolean; toggleTheme: () => void; heading: Ref<HTMLHeadingElement>
  go: (route: EntryRoute) => void; identity: DemoIdentity | null; signedIn: boolean; onboarded: boolean
  openWorkspace: () => void; openSimulator: () => void; authenticate: (email: string, password: string, name?: string) => Promise<void>; finish: (setup: PortfolioSetup) => void
}

export default function EntryFlow(p: Props) {
  if (p.route === 'Login') return <AuthView key={p.route} {...p} />
  return <div className="flex min-h-dvh flex-col bg-page text-ink">
    <header className="border-b border-line bg-surface">
      <div className={`${shell} flex min-h-[68px] flex-wrap items-center justify-between gap-x-3 gap-y-1 py-2`}>
        <a className="flex min-h-11 items-center gap-2 rounded-lg text-lg font-semibold tracking-tight sm:text-[21px]" href="#landing" onClick={e => { e.preventDefault(); p.go('Landing') }}><BrandMark /><span>RippleRisk <span className="text-primary">AI</span></span></a>
        {p.route === 'Landing' && <nav aria-label="Product sections" className="hidden items-center gap-4 lg:flex">{[['Features','features'],['How it works','how-it-works'],['About','about'],['FAQ','faq']].map(([label,id]) => <a className="flex min-h-11 items-center text-sm font-semibold text-muted hover:text-primary" href={`#${id}`} key={id} onClick={e => { e.preventDefault(); document.getElementById(id)?.scrollIntoView(); document.getElementById(id)?.focus({ preventScroll: true }) }}>{label}</a>)}</nav>}
        <nav aria-label="Account navigation" className="flex flex-wrap items-center gap-1 sm:gap-2">
          <button className={iconButton} aria-label={p.dark ? 'Use light mode' : 'Use dark mode'} title={p.dark ? 'Use light mode' : 'Use dark mode'} onClick={p.toggleTheme}>{p.dark ? <Sun size={18} /> : <Moon size={18} />}</button>
          {p.route === 'Landing' ? p.signedIn ? <button className={primary} onClick={p.openWorkspace}>Open workspace <ArrowRight size={16} /></button> : <><EntryLink target="Login" go={p.go} className={`${secondary} px-3`}>Log in</EntryLink><EntryLink target="Sign Up" go={p.go} className={`${primary} px-3`}>Sign up</EntryLink></> : <EntryLink target="Landing" go={p.go} className={`${secondary} px-3`}><ArrowLeft size={15} /> Home</EntryLink>}
        </nav>
      </div>
    </header>
    {p.route === 'Landing' ? <Landing {...p} /> : p.route === 'Onboarding' ? <Onboarding heading={p.heading} finish={p.finish} /> : <AuthView key={p.route} {...p} />}
    <footer className="mt-auto border-t border-line bg-surface text-sm text-muted"><div className={`${shell} flex flex-wrap items-center justify-between gap-x-4 gap-y-2 py-4`}><span className="flex items-center gap-2"><ShieldCheck size={17} className="shrink-0 text-primary" /> Market research and hypothetical risk scenarios.</span><span>RippleRisk AI</span></div></footer>
  </div>
}

function EntryLink({ target, go, className, children }: { target: EntryRoute; go: Props['go']; className: string; children: ReactNode }) {
  return <a href={`#${target.toLowerCase().replaceAll(' ', '-')}`} className={className} onClick={e => { e.preventDefault(); go(target) }}>{children}</a>
}

function Landing(p: Props) {
  const content = useRef<HTMLElement>(null)
  useEffect(() => {
    if (!content.current || typeof IntersectionObserver === 'undefined' || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const observer = new IntersectionObserver(items => items.forEach(item => {
      if (item.isIntersecting) { item.target.classList.add('motion-safe:animate-reveal'); observer.unobserve(item.target) }
    }), { threshold: .12 })
    content.current.querySelectorAll('section[id]').forEach(section => observer.observe(section))
    return () => observer.disconnect()
  }, [])
  return <main ref={content} className={shell}>
    <section className="grid items-center gap-7 pt-8 pb-9 sm:py-14 lg:grid-cols-[minmax(0,.94fr)_minmax(0,1.06fr)] lg:gap-12 xl:py-20">
      <div className="min-w-0">
        <div className={`${kicker} mb-4 flex items-center gap-2`}><span className="h-px w-6 bg-primary" /> Portfolio risk intelligence</div>
        <h1 ref={p.heading} tabIndex={-1} className="max-w-xl text-[clamp(2.65rem,5.45vw,5rem)] leading-[1.01] font-semibold tracking-[-.065em] text-balance">See how financial <span className="text-primary">risk travels.</span></h1>
        <p className="mt-5 max-w-lg text-base leading-relaxed text-muted sm:text-lg">See who depends on whom. Simulate a market shock and trace what it could mean for your portfolio.</p>
        <div className="mt-6 flex flex-wrap gap-2.5">
          <button className={primary} onClick={p.openWorkspace}>{p.signedIn && !p.onboarded ? 'Continue setup' : p.signedIn ? 'Open dashboard' : 'Sign in to explore'} <ArrowRight size={17} /></button>
          <button className={secondary} onClick={p.openSimulator}>Try a simulation <ArrowUpRight size={16} /></button>
        </div>
        <p className="mt-4 flex items-start gap-2 text-sm text-muted"><LockKeyhole size={16} className="mt-0.5 shrink-0" /> Your saved portfolios are tied to your account.</p>
      </div>
      <RiskArtwork />
    </section>
    <section id="features" tabIndex={-1} aria-labelledby="workflow-title" className="border-t border-line py-7 sm:py-9">
      <p className={kicker}>Inside the workspace</p><h2 id="workflow-title" className="mt-1 text-2xl font-semibold tracking-tight sm:text-3xl">From market event to portfolio exposure</h2>
      <div className="mt-5 grid divide-y divide-line rounded-xl border border-line bg-surface sm:grid-cols-3 sm:divide-x sm:divide-y-0">{benefits.map(({ title, text, icon: Icon }, i) => <article className="p-4 sm:p-5" key={title}><div className="flex items-center justify-between text-primary"><Icon size={20} /><span className="font-mono text-sm text-muted">0{i + 1}</span></div><h3 className="mt-3 text-lg font-semibold tracking-tight">{title}</h3><p className="mt-1 text-sm leading-relaxed text-muted">{text}</p></article>)}</div>
    </section>
    <section id="how-it-works" tabIndex={-1} className="grid gap-5 border-t border-line py-7 md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]"><div><p className={kicker}>How it works</p><h2 className="mt-1 text-2xl font-semibold tracking-tight">Follow an event through the network</h2><p className="mt-2 text-sm leading-relaxed text-muted">Pick a company, choose a hypothetical disruption, and trace which relationships transmit the shock. The result shows possible exposure, not a forecast.</p><button className={`${primary} mt-4`} onClick={p.openSimulator}>Open Shock Simulator <ArrowRight size={16} /></button></div><div className={`${card} p-5`}><p className="font-semibold">Example: a production shutdown</p><ol className="mt-3 grid gap-3 text-sm text-muted">{['An automaker cuts production.', 'Suppliers may receive fewer orders.', 'A portfolio with those holdings may be exposed.'].map((step,i) => <li key={step} className="flex items-center gap-3"><span className="grid size-7 shrink-0 place-items-center rounded-lg bg-selected font-semibold text-primary">{i+1}</span>{step}</li>)}</ol></div></section>
    <section id="about" tabIndex={-1} className="border-t border-line py-7"><h2 className="text-2xl font-semibold tracking-tight">Indian market research, with visible data limits</h2><p className="mt-2 max-w-2xl text-sm leading-relaxed text-muted">Explore NSE and BSE listings, historical prices, source-linked company relationships and research results. Each view identifies data availability and model limitations.</p></section>
    <section id="faq" tabIndex={-1} className="border-t border-line py-7"><h2 className="text-2xl font-semibold tracking-tight">Frequently asked questions</h2><div className="mt-3 divide-y divide-line">{[['Are these live prices?','The workspace shows saved exchange closes and broker quotes when available, with source and date information.'],['Do I need an account to explore?','Yes. Sign in or register to use the dashboard and save your workspace.'],['Does a simulation predict an investment loss?','No. It shows a hypothetical outcome based on selected assumptions and incomplete relationships.']].map(([q,a]) => <details key={q}><summary className="flex min-h-11 items-center font-semibold">{q}</summary><p className="pb-4 text-sm text-muted">{a}</p></details>)}</div></section>
  </main>
}

function RiskArtwork() {
  const [spread, setSpread] = useState(false)
  const nodes = [[71, 111], [134, 48], [294, 49], [367, 127], [302, 207], [113, 211]] as const
  return <figure className="min-w-0 overflow-hidden rounded-xl border border-[#355666] bg-ocean text-foam shadow-[0_16px_40px_#0B243328]">
    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#355666] px-4 py-4 sm:px-6">
      <span className="flex items-center gap-2 text-sm font-semibold"><Network size={17} className="text-aqua" /> Company relationship map</span><span className="rounded border border-[#6B8B9B] px-2 py-1 text-xs text-mist">Illustrative scenario</span>
    </div>
    <div className="relative bg-[radial-gradient(ellipse_at_center,#1A485D_0%,#0B2433_78%)] px-3 py-2 sm:px-6">
      <svg aria-hidden="true" viewBox="0 0 440 252" className="mx-auto block w-full max-w-[510px]">
        <defs><pattern id="risk-dots" width="16" height="16" patternUnits="userSpaceOnUse"><path d="M16 0H0V16" fill="none" stroke="#7098AB" strokeOpacity=".24" /></pattern></defs>
        <path d="M0 0H440V252H0Z" fill="url(#risk-dots)" />
        {[53, 83, 115].map((r, i) => <path key={r} d="M-1-1C-.87-1.08-.25-1.14.27-.96C.81-.79 1.13-.43 1.12.08C1.11.68.55 1.03-.1 1.01C-.74.99-1.23.65-1.19.08C-1.18-.44-1.15-.84-1-1Z" transform={`translate(219 126) rotate(${i * 9}) scale(${r} ${r * .82})`} vectorEffect="non-scaling-stroke" fill="none" stroke={spread && i === 1 ? '#F2B544' : '#628A9C'} strokeDasharray={i === 2 ? '3 6' : undefined} />)}
        <path d="M71 111L134 48 294 49 367 127 302 207 113 211 71 111M134 48L113 211M294 49L302 207" stroke="#628A9C" fill="none" strokeDasharray="4 5" />
        {nodes.map(([x, y], i) => { const hit = spread && (i === 1 || i === 3); return <g key={x}><path d={`M219 126L${x} ${y}`} stroke={hit ? '#F2B544' : '#83B5C8'} strokeWidth={hit ? 2.5 : 1.5} strokeDasharray={hit ? undefined : '5 5'} /><circle cx={x} cy={y} r={hit ? 14 : 11} fill="#153747" stroke={hit ? '#F2B544' : '#A9E6F4'} strokeWidth="2" /><circle cx={x} cy={y} r="3" fill={hit ? '#F2B544' : '#A9E6F4'} /></g> })}
        <circle cx="219" cy="126" r="31" fill="#153747" stroke="#F2B544" strokeWidth="2" /><circle cx="219" cy="126" r="23" fill="#F2B544" />
        <path d="M224 110L209 129H218L215 142 229 122H220Z" fill="#0B2433" />
      </svg>
    </div>
    <figcaption className="flex flex-wrap items-center justify-between gap-3 border-t border-[#355666] px-4 py-4 text-sm text-mist sm:px-6">
      <span role="status"><strong className="block text-foam">Supply disruption</strong> {spread ? 'Two linked companies affected' : 'No shock applied'}</span><button className="min-h-11 rounded-md border border-[#6B8B9B] bg-ocean-raised px-3 font-semibold text-white hover:bg-[#215167]" aria-pressed={spread} onClick={() => setSpread(!spread)}>{spread ? 'Reset preview' : 'Preview shock'}</button>
    </figcaption>
  </figure>
}

function AuthView(p: Props) {
  const signup = p.route === 'Sign Up'
  const params = new URLSearchParams(window.location.hash.split('?')[1])
  const resetCode = !signup ? params.get('reset') : null
  const verifyCode = !signup ? params.get('verify') : null
  const googleError = !signup ? params.get('google') : null
  const { data: providers } = useData<{ email: boolean; google: boolean; shared?: boolean }>('auth/providers')
  const [recover, setRecover] = useState(false)
  const [messageText, setMessageText] = useState('')
  const [finished, setFinished] = useState(false)
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [visible, setVisible] = useState(false)
  const [error, setError] = useState<{ field: 'name' | 'email' | 'password'; message: string } | null>(null)
  const form = useRef<HTMLFormElement>(null)
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState('')
  async function submit(e: FormEvent) {
    e.preventDefault()
    const address = email.trim().toLowerCase()
    function fail(field: 'name' | 'email' | 'password', message: string) {
      setError({ field, message }); (form.current?.elements.namedItem(field) as HTMLInputElement | null)?.focus()
    }
    if (busy) return
    if (signup && !name.trim()) return fail('name', 'Enter a display name.')
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(address)) return fail('email', 'Enter a valid email address.')
    if (password.length < 12 || password.length > 128) return fail('password', 'Use 12 to 128 characters.')
    setBusy(true)
    setFailure('')
    try {
      await p.authenticate(address, password, signup ? name.trim() : undefined)
    } catch (error) {
      setFailure(error instanceof Error ? error.message : 'Unable to sign in.')
    } finally {
      setBusy(false)
    }
  }
  const message = (field: 'name' | 'email' | 'password') => error?.field === field ? <span role="alert" id={`${field}-error`} className="font-medium text-risk">{error.message}</span> : null
  const state = (field: 'name' | 'email' | 'password') => ({ 'aria-invalid': error?.field === field || undefined, 'aria-describedby': error?.field === field ? `${field}-error` : undefined })
  async function confirmEmailLink(event: FormEvent) {
    event.preventDefault()
    if (busy) return
    if (recover && !providers?.email) return
    setBusy(true)
    setFailure('')
    setMessageText('')
    try {
      if (resetCode) {
        await request('auth/recovery/confirm', { code: resetCode, password })
        setPassword('')
        setMessageText('Password updated. Sign in with your new password.')
        setFinished(true)
      } else if (verifyCode) {
        await request('auth/verification/confirm', { code: verifyCode })
        setMessageText('Email verified.')
        setFinished(true)
      } else {
        await request('auth/recovery', { email })
        setMessageText('If this address has a verified password account, a reset link will be sent.')
      }
    } catch (error) {
      setFailure(error instanceof Error ? error.message : 'Unable to complete the request.')
    } finally {
      setBusy(false)
    }
  }
  function returnToLogin() {
    if (resetCode || verifyCode) {
      window.location.replace('/#login')
      window.location.reload()
    } else {
      setRecover(false)
      setFailure('')
      setMessageText('')
    }
  }
  const fields = resetCode || verifyCode || recover ? <form className="mt-5 grid gap-4" onSubmit={confirmEmailLink}>
      {!finished && resetCode && <label className={label}>New password<input className={control} type="password" autoComplete="new-password" required minLength={12} maxLength={128} value={password} onChange={e => setPassword(e.target.value)} /></label>}
      {recover && providers?.email && <label className={label}>Email<input className={control} type="email" autoComplete="username" required value={email} onChange={e => setEmail(e.target.value)} /></label>}
      {recover && !providers && <p role="status" className="text-sm text-muted">Checking password recovery…</p>}
      {recover && providers && !providers.email && <p role="status" className="text-sm text-muted">Password recovery is currently unavailable. Please contact the dashboard owner.</p>}
      {messageText && <p role="status" className="text-sm text-muted">{messageText}</p>}
      {failure && <p role="alert" className="text-sm text-risk">{failure}</p>}
      {!finished && (!recover || providers?.email) && <button className={primary} disabled={busy}>{busy ? 'Please wait…' : resetCode ? 'Set new password' : verifyCode ? 'Verify email' : 'Send reset link'}</button>}
      <button type="button" className={secondary} onClick={returnToLogin}>Back to sign in</button>
    </form> : <>
      <form className="mt-5 grid gap-4" noValidate ref={form} onSubmit={submit}>
        {signup && <label className={label}>Display name<input className={control} name="name" required autoComplete="nickname" maxLength={40} placeholder="Your name" value={name} {...state('name')} onChange={e => { setName(e.target.value); setError(null) }} />{message('name')}</label>}
        <label className={label}>Email<input className={control} name="email" type="email" required autoComplete="username" maxLength={254} value={email} {...state('email')} onChange={e => { setEmail(e.target.value); setError(null) }} />{message('email')}</label>
        <div className={label}><label htmlFor="account-password">Password</label><div className="flex gap-2"><input id="account-password" className={`${control} flex-1`} name="password" type={visible ? 'text' : 'password'} required autoComplete={signup ? 'new-password' : 'current-password'} maxLength={128} value={password} {...state('password')} onChange={e => { setPassword(e.target.value); setError(null) }} /><button type="button" className={iconButton} aria-label={visible ? 'Hide password' : 'Show password'} onClick={() => setVisible(!visible)}>{visible ? <EyeOff size={18} /> : <Eye size={18} />}</button></div>{message('password')}</div>
        {failure && <p role="alert" className="text-sm text-risk">{failure}</p>}
        <button className={primary} type="submit" disabled={busy}>{busy ? 'Please wait…' : signup ? 'Create account' : 'Sign in'} <ArrowRight size={17} /></button>
      </form>
      {googleError && <p role="alert" className="mt-3 text-sm text-risk">{googleError === 'existing' ? 'Sign in with your existing password, then connect Google in Settings → Profile.' : 'Google sign-in could not be completed. Try again.'}</p>}
      {providers?.google && <a className={`${secondary} mt-3 w-full`} href="/api/auth/google/start">Continue with Google</a>}
      {signup && providers?.shared && <p className="mt-3 text-sm text-muted">Use the account you created on this shared dashboard. It stays available after a restart, even if the sharing link changes. Private local accounts are separate.</p>}
      {signup && providers && !providers.google && <p className="mt-3 text-sm text-muted">Google sign-in is not configured here. Email/password sign-in is available.</p>}
      {!signup && <button type="button" className={`${secondary} mt-3 w-full`} disabled={busy} onClick={() => { setRecover(true); setFailure('') }}>Forgot password?</button>}
      <div className="mt-3 flex flex-wrap items-center gap-x-2 text-sm text-muted">{signup ? 'Already started?' : 'New here?'} <EntryLink target={signup ? 'Login' : 'Sign Up'} go={p.go} className="inline-flex min-h-11 items-center font-semibold text-primary underline underline-offset-2">{signup ? 'Log in' : 'Sign up'}</EntryLink></div>
  </>
  if (!signup) return <main className="grid min-h-dvh bg-page text-ink lg:grid-cols-2">
    <section className="flex flex-col justify-center gap-5 bg-ocean p-8 text-white sm:p-12">
      <a href="#landing" className="self-start font-semibold text-aqua" onClick={e => { e.preventDefault(); p.go('Landing') }}>RippleRisk AI</a>
      <p className="text-4xl font-semibold">Understand the risks connecting your investments.</p>
      <p>Indian equity research, portfolio simulations and company disclosures in your personal workspace.</p>
    </section>
    <section className="grid place-items-center p-8">
      <div className="w-full max-w-sm">
        <h1 ref={p.heading} tabIndex={-1} className={pageTitle}>{verifyCode ? 'Verify your email' : resetCode || recover ? 'Reset password' : 'Welcome back'}</h1>
        <p className="mt-2 text-sm text-muted">{verifyCode ? 'Confirm your address for account recovery.' : resetCode ? 'Choose a password of at least 12 characters.' : recover ? 'Use the verified email on your local account.' : 'Sign in to access your saved workspace.'}</p>
        {fields}
      </div>
    </section>
  </main>
  return <main className={`${shell} grid max-w-5xl items-start gap-5 py-8 sm:py-12 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]`}>
    <section className={`${card} p-5 sm:p-7`}>
      <Badge>Local account</Badge>
      <h1 ref={p.heading} tabIndex={-1} className={`${pageTitle} mt-3`}>Create your account</h1>
      <p className="mt-2 text-sm text-muted">Choose a display name and a password of at least 12 characters.</p>
      {fields}
    </section>
    <aside className="rounded-xl border border-[#355666] bg-ocean p-5 text-foam sm:p-7"><BriefcaseBusiness size={23} className="text-aqua" /><h2 className="mt-4 text-2xl font-semibold tracking-tight">Your first portfolio</h2><p className="mt-2 text-sm leading-relaxed text-mist">Add your holdings and explore portfolio analytics after creating your account.</p><div className="mt-5 border-t border-[#6B8B9B] pt-4 text-sm leading-relaxed text-mist"><p className="font-semibold text-foam">Local account storage</p><p className="mt-1">Saved workspaces are tied to your account on this computer.</p></div></aside>
  </main>
}

function downloadTemplate() {
  const url = URL.createObjectURL(new Blob([samplePortfolioCsv], { type: 'text/csv;charset=utf-8' }))
  const link = document.createElement('a'); link.href = url; link.download = 'ripplerisk-holdings-template.csv'; link.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function Onboarding({ heading, finish }: Pick<Props, 'heading' | 'finish'>) {
  const [method, setMethod] = useState<PortfolioSetup['method']>('csv')
  const [file, setFile] = useState<{ name: string; holdings: Holding[] } | null>(null)
  const [stage, setStage] = useState(0)
  const [name, setName] = useState('My portfolio')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const input = useRef<HTMLInputElement>(null)
  const nameInput = useRef<HTMLInputElement>(null)
  const reading = useRef(0)
  const stageHeading = useRef<HTMLHeadingElement>(null)
  const focusStage = useRef(false)
  useEffect(() => () => { reading.current++ }, [])
  useEffect(() => { if (focusStage.current) { stageHeading.current?.focus(); focusStage.current = false } }, [stage])
  const holdings = method === 'csv' ? (file?.holdings ?? []) : method === 'sample' ? mockPortfolio : []
  const changeStage = (next: number) => { setError(''); focusStage.current = true; setStage(next) }
  async function load(selected: File) {
    const sequence = ++reading.current
    setBusy(true); setError(''); setFile(null)
    try {
      const parsed = await readPortfolioCsv(selected)
      if (reading.current === sequence) setFile({ name: selected.name, holdings: parsed })
    } catch (err) {
      if (reading.current === sequence) setError(err instanceof Error ? err.message : 'Could not read the file. Choose another CSV.')
    } finally { if (reading.current === sequence) setBusy(false) }
  }
  function submit(e: FormEvent) {
    e.preventDefault()
    if (stage === 0) {
      if (method === 'csv' && !file) { setError('Choose a valid CSV file, or select a different way to start.'); input.current?.focus(); return }
      changeStage(1)
    } else {
      if (!name.trim()) { setError('Enter a portfolio name.'); nameInput.current?.focus(); return }
      finish({ name: name.trim(), method, holdings })
    }
  }
  return <main className={`${shell} max-w-5xl py-7 sm:py-10`}>
    <div className={kicker}>First-time setup</div><h1 ref={heading} tabIndex={-1} className={`${pageTitle} mt-2`}>Set up your portfolio</h1>
    <p className="mt-2 text-sm text-muted">Choose your starting holdings and review them before opening the workspace.</p>
    <ol aria-label="Setup progress" className="my-5 grid grid-cols-2 gap-2 sm:gap-3">{['Add holdings', 'Review portfolio'].map((text, i) => <li key={text} aria-current={i === stage ? 'step' : undefined} className={`flex min-h-12 items-center gap-2 rounded-lg border px-3 py-2 text-sm font-semibold ${i === stage ? 'border-primary bg-depth text-primary' : 'border-line bg-surface text-muted'}`}><span className={`grid size-7 shrink-0 place-items-center rounded-full ${i <= stage ? 'bg-button text-white' : 'bg-depth'}`}>{i < stage ? <Check size={16} aria-label="Complete" /> : i + 1}</span>{text}</li>)}</ol>
    <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1.65fr)_minmax(0,1fr)]">
      <form noValidate onSubmit={submit} className={`${card} grid min-w-0 gap-4 p-4 sm:p-6`}>
        <div><h2 ref={stageHeading} tabIndex={-1} className="text-xl font-semibold tracking-tight">{stage === 0 ? 'How would you like to start?' : 'Review your starting holdings'}</h2><p className="mt-1 text-sm text-muted">{stage === 0 ? 'Import a CSV of fictional holdings, use our example, or add holdings later.' : 'Confirm what will be added to your workspace for this session.'}</p></div>
        {stage === 0 ? <>
          <fieldset className="grid min-w-0 gap-2"><legend className="sr-only">Source of holdings</legend>{([{ id: 'csv', title: 'Import a CSV', detail: 'Upload a file of demo tickers and share counts.', icon: Upload }, { id: 'sample', title: 'Use a sample portfolio', detail: 'Start with fictional positions and prices.', icon: BriefcaseBusiness }, { id: 'empty', title: 'Start empty', detail: 'Add holdings from My Portfolio later.', icon: FileSpreadsheet }] as const).map(({ id, title, detail, icon: Icon }) => <label key={id} className={`flex min-h-14 cursor-pointer items-center gap-3 rounded-lg border p-3 text-sm ${method === id ? 'border-primary bg-depth' : 'border-line hover:bg-depth'}`}><Icon size={18} className="shrink-0 text-primary" /><span className="min-w-0 flex-1"><strong className="block">{title}</strong><span className="text-muted">{detail}</span></span><input type="radio" name="import-method" checked={method === id} className="size-4 shrink-0 accent-primary" onChange={() => { ++reading.current; setBusy(false); setMethod(id); setError('') }} /></label>)}</fieldset>
          {method === 'csv' && <div className="grid min-w-0 gap-2 rounded-lg border border-dashed border-primary bg-depth p-3 sm:p-4"><label className={label} htmlFor="setup-csv">Portfolio CSV</label><input ref={input} id="setup-csv" type="file" accept=".csv,text/csv" aria-invalid={!!error || undefined} aria-describedby={error ? 'csv-hint setup-error' : 'csv-hint'} className={`${control} w-full file:mr-2 file:rounded file:bg-depth file:px-2 file:py-1 file:font-semibold file:text-primary`} onChange={e => { const selected = e.target.files?.[0]; if (selected) void load(selected); e.target.value = '' }} /><p id="csv-hint" className="text-sm text-muted">CSV up to 1 MB. Include <code>ticker,shares</code> and optionally <code>cost</code>.</p>{busy && <p role="status" className="text-sm text-muted">Checking file…</p>}{file && <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-gain"><p role="status" className="min-w-0 wrap-anywhere"><strong>{file.name}</strong> · {file.holdings.length} ready to import</p><button type="button" className={secondary} onClick={() => { setFile(null); input.current?.focus() }}>Remove file</button></div>}</div>}
        </> : <>
          <label className={label}>Portfolio name<input ref={nameInput} className={control} required maxLength={45} value={name} aria-invalid={!!error || undefined} aria-describedby={error ? 'setup-error' : undefined} onChange={e => { setName(e.target.value); setError('') }} /></label>
          {holdings.length ? <table className="w-full table-fixed text-left text-sm"><caption className="pb-2 text-left font-semibold">{holdings.length} {holdings.length === 1 ? 'holding' : 'holdings'} · {method === 'sample' ? 'Sample portfolio' : 'CSV preview'}</caption><thead className="text-muted"><tr><th className="w-[48%] py-2" scope="col">Company</th><th className="py-2 text-right" scope="col">Shares</th><th className="py-2 pl-2 text-right" scope="col">Cost/share</th></tr></thead><tbody>{holdings.map(h => <tr className="border-t border-line" key={h.id}><th scope="row" className="py-2 pr-1 font-medium wrap-anywhere">{company(h.id).name}<span className="block text-muted">{h.id}</span></th><td className="text-right wrap-anywhere">{h.shares.toLocaleString('en-IN')}</td><td className="pl-2 text-right wrap-anywhere">{h.cost === undefined ? 'Sample' : money(h.cost)}</td></tr>)}</tbody></table> : <div className="rounded-lg bg-depth p-4 text-sm"><p className="font-semibold">No holdings yet</p><p className="mt-1 text-muted">You can add or import holdings in My Portfolio after setup.</p></div>}
        </>}
        {error && <p role="alert" id="setup-error" className="rounded-lg border border-risk bg-risk-bg p-3 text-sm text-risk">{error}</p>}
        <div className="flex flex-wrap justify-between gap-2 border-t border-line pt-4">{stage === 1 && <button className={secondary} type="button" onClick={() => changeStage(0)}><ArrowLeft size={16} /> Back</button>}<button className={`${primary} ml-auto disabled:brightness-90`} disabled={busy}>{stage === 0 ? 'Review portfolio' : 'Open workspace'} <ArrowRight size={17} /></button></div>
      </form>
      <aside className={`${card} p-4 sm:p-5`}>
        <span className="grid size-10 place-items-center rounded-lg bg-depth text-primary"><FileSpreadsheet size={19} /></span>
        <h2 className="mt-3 text-lg font-semibold tracking-tight">CSV format</h2><p className="mt-1 text-sm text-muted">Use fictional tickers such as VYRA or SURY. Leave cost blank to use the demo cost per share.</p>
        <pre className="my-3 overflow-x-auto rounded-lg bg-depth p-3 text-sm text-ink">{samplePortfolioCsv.trim()}</pre>
        <button className={secondary} type="button" onClick={downloadTemplate}><Download size={16} /> Download template</button>
        <p className="mt-3 text-sm text-muted">Files are read in your browser and aren’t uploaded to a server.</p>
      </aside>
    </div>
  </main>
}
