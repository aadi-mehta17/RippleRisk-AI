import { type ReactNode } from 'react'
import { Activity } from 'lucide-react'

export const card = 'min-w-0 rounded-xl border border-line bg-surface shadow-[0_1px_2px_#081b1210]'
export const control = 'min-h-11 min-w-0 max-w-full rounded-md border border-control-line bg-surface px-3 py-2 text-sm text-ink aria-invalid:border-risk placeholder:text-muted disabled:bg-depth'
export const button = 'inline-flex min-h-11 min-w-0 items-center justify-center gap-2 rounded-md px-3.5 py-2 text-sm leading-snug font-semibold [&>svg]:shrink-0'
export const primary = `${button} border border-transparent bg-button text-white hover:brightness-110 disabled:bg-depth disabled:text-muted`
export const secondary = `${button} border border-control-line bg-surface text-ink hover:bg-depth disabled:border-line disabled:text-muted aria-pressed:bg-selected aria-pressed:text-primary`
export const iconButton = 'grid size-11 shrink-0 place-items-center rounded-md border border-control-line bg-surface hover:bg-depth disabled:border-line disabled:text-muted'
export const figure = 'font-sans tabular-nums tracking-[-.035em]'
export const eyebrowStyle = 'text-sm leading-snug font-semibold tracking-[.08em] text-primary uppercase'
export const pageTitle = 'text-[clamp(2rem,3.3vw,2.75rem)] leading-[1.1] font-semibold tracking-[-.05em] wrap-anywhere'

export function TableScroll({ label, children }: { label: string; children: ReactNode }) {
  return <div className="min-w-0 max-w-full">
    <p className="px-4 pb-2 text-xs text-muted sm:hidden">Swipe sideways to see all columns.</p>
    <div role="region" aria-label={label} tabIndex={0} className="table-scroll max-w-full overflow-auto overscroll-x-contain">{children}</div>
  </div>
}

export function Badge({ children, tone = 'blue' }: { children: ReactNode; tone?: 'blue' | 'amber' | 'red' }) {
  return <span className={`inline-flex max-w-full items-center gap-1.5 rounded px-2 py-1 text-xs leading-snug font-semibold [&>svg]:shrink-0 ${tone === 'red' ? 'bg-risk-bg text-risk' : tone === 'amber' ? 'bg-warn-bg text-warn' : 'bg-selected text-primary'}`}>{children}</span>
}
export function Metric({ label, value, detail, icon: Icon, warning }: { label: string; value: string; detail: string; icon: typeof Activity; warning?: boolean }) {
  return <article className={`${card} @container p-4 sm:p-5`}>
    <div className="flex items-start justify-between gap-2"><h2 className="text-sm leading-snug font-semibold text-muted">{label}</h2><Icon aria-hidden="true" size={17} className={`mt-0.5 hidden shrink-0 @min-[145px]:block ${warning ? 'text-warn' : 'text-primary'}`} /></div>
    <p className={`${figure} mt-2 text-[clamp(1.125rem,9cqi,2rem)] leading-tight font-medium wrap-anywhere ${warning ? 'text-warn' : ''}`}><span key={value} className="inline-block motion-safe:animate-value-in">{value}</span></p>
    <p className="mt-1.5 text-sm leading-snug text-muted">{detail}</p>
  </article>
}
export const riskTone = (value: number) => value < 20 ? 'bg-gain-bg text-gain' : value < 40 ? 'bg-selected text-primary' : value < 60 ? 'bg-warn-bg text-warn' : value < 80 ? 'bg-orange-bg text-orange-risk' : 'bg-risk-bg text-risk'
export function RippleLoading({ children }: { children: ReactNode }) {
  return <div role="status" className="grid min-h-[270px] place-content-center justify-items-center gap-3 bg-depth p-5 text-sm text-muted">
    <svg aria-hidden="true" width="48" height="48" viewBox="0 0 48 48" className="text-primary"><circle cx="24" cy="24" r="16" className="origin-center motion-safe:animate-[sonar_1.4s_ease-out_infinite]" fill="none" stroke="currentColor" /><circle cx="24" cy="24" r="10" fill="none" stroke="currentColor" /><circle cx="24" cy="24" r="3" fill="currentColor" /></svg>{children}
  </div>
}
export function CardHead({ title, subtitle, children }: { title: string; subtitle?: string; children?: ReactNode }) {
  return <div className="flex flex-wrap items-start justify-between gap-x-5 gap-y-3 px-4 pt-5 pb-4 sm:px-5"><div className="min-w-0 flex-[1_1_14rem]"><h2 className="text-[19px] leading-tight font-semibold tracking-[-.025em] wrap-anywhere">{title}</h2>{subtitle && <p className="mt-1 max-w-prose text-sm leading-snug text-muted">{subtitle}</p>}</div>{children}</div>
}
