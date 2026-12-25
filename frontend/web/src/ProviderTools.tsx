import { useEffect, useState } from 'react'
import { CardHead, card, control, secondary } from './dashboard-ui'
import { exportCsv, Sparkline } from './MarketDirectory'
import { quoteMoney } from './market-service'
import { request, useData } from './local'
import type { Exchange } from './contracts'

type ProviderQuotes = {
  source: string
  received_at: string
  items: { key: string; symbol: string; price: number; traded_at: string | null }[]
}

type CandleHistory = { source: string; venue: Exchange; isin: string; complete: boolean; items: { day: string; open: number; high: number; low: number; close: number; volume: number }[] }

export function ProviderQuotes({ isin, venue = 'NSE' }: { isin?: string; venue?: Exchange }) {
  const [snapshot, setSnapshot] = useState<ProviderQuotes>()
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState('')
  const [days, setDays] = useState(90)
  const [history, setHistory] = useState<CandleHistory>()
  const [historyBusy, setHistoryBusy] = useState(false)
  const [historyFailure, setHistoryFailure] = useState('')
  useEffect(() => { setSnapshot(undefined); setHistory(undefined); setFailure(''); setHistoryFailure('') }, [isin, venue])
  async function refresh() {
    if (busy) return
    setBusy(true)
    setFailure('')
    try {
      const query = isin ? '?' + new URLSearchParams({ isin, venue }) : ''
      setSnapshot(await request<ProviderQuotes>('provider/quotes' + query))
    } catch (error) {
      setFailure(error instanceof Error ? error.message : 'Quote request failed.')
    } finally { setBusy(false) }
  }
  async function loadHistory() {
    if (!isin || historyBusy) return
    setHistoryBusy(true); setHistoryFailure(''); setHistory(undefined)
    try {
      setHistory(await request<CandleHistory>('provider/history?' + new URLSearchParams({ isin, venue, days: String(days) })))
    } catch (error) {
      setHistoryFailure(error instanceof Error ? error.message : 'Historical data request failed.')
    } finally { setHistoryBusy(false) }
  }
  return <section className={card}>
    <CardHead title={isin ? venue + ' quote snapshot' : 'Market indices'} subtitle="Provider snapshots are separate from the saved closing-price archive.">
      <button type="button" className={secondary} onClick={refresh} disabled={busy}>{busy ? 'Fetching…' : 'Fetch current quotes'}</button>
    </CardHead>
    {failure && <p role="alert" className="px-5 pb-4 text-sm text-risk">{failure}</p>}
    {snapshot && <div className="grid gap-3 px-5 pb-4 sm:grid-cols-3">
      {snapshot.items.map(item => <article key={item.key} className="rounded-lg bg-depth p-3">
        <p>{item.symbol}</p><strong>{quoteMoney(item.price)}</strong>
        <p className="text-sm text-muted">{item.traded_at ? 'Last trade ' + new Date(item.traded_at).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' }) + ' IST' : 'Trade time unavailable'}</p>
      </article>)}
      {!snapshot.items.length && <p>No matching provider quotes returned.</p>}
      <p className="text-sm text-muted sm:col-span-3">{snapshot.source} · Retrieved {new Date(snapshot.received_at).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' })} IST</p>
    </div>}
    {isin && <div className="grid gap-3 border-t border-line px-5 py-4"><div className="flex flex-wrap items-center justify-between gap-2"><div><h3 className="font-semibold">Historical daily prices</h3><p className="text-sm text-muted">Kotak Neo · Completed daily candles</p></div><div className="flex flex-wrap gap-2"><select className={control} value={days} aria-label="Historical date range" onChange={e => { setDays(Number(e.target.value)); setHistory(undefined) }} disabled={historyBusy}>{[[30, '1 month'], [90, '3 months'], [180, '6 months'], [365, '1 year'], [730, '2 years']].map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select><button className={secondary} onClick={loadHistory} disabled={historyBusy}>{historyBusy ? 'Fetching…' : 'Fetch history'}</button></div></div>
      {historyFailure && <p role="alert" className="text-sm text-risk">{historyFailure}</p>}
      {history && !history.complete && <p role="status" className="text-sm text-muted">Partial date range returned. The provider temporarily stopped responding. Fetch history again later to continue.</p>}
      {history && history.venue === venue && history.isin === isin && <><p className="text-sm text-muted">{history.items.length} trading sessions{history.items.length > 0 && ` · ${history.items[0].day} to ${history.items.at(-1)!.day}`}</p>{history.items.length > 0 && <><div className="rounded-lg bg-depth p-3"><div className="flex justify-between text-sm"><span>Closing price</span><strong>{quoteMoney(history.items.at(-1)!.close)}</strong></div><div className="mt-2 [&_svg]:h-24 [&_svg]:max-w-none"><Sparkline values={history.items.map(item => item.close)} label="Historical daily close trend" /></div></div><button className={`${secondary} justify-self-start`} onClick={() => exportCsv(`ripplerisk-${venue}-${isin}-history`, [['Date', 'Open', 'High', 'Low', 'Close', 'Volume'], ...history.items.map(item => [item.day, item.open, item.high, item.low, item.close, item.volume])])}>Download historical OHLCV CSV</button></>}</>}
    </div>}
  </section>
}

type Audit = {
  venues: Record<string, { as_of: string; listed: number; traded: number; no_close: number }>
  invalid_prices: number
  duplicate_quote_keys: number
  review: { isin: string; company: string; reason: string }[]
  provider_audit?: { file_modified: number; venues: Record<string,{checked: number; quotes: number; unmapped: number; no_price: number; failed: number; latest_quote_date: string | null; latest_date_quotes: number; undated_quotes: number}> } | null
}
export function DataReview() {
  const { data, error } = useData<Audit>('market/quality')
  const [query,setQuery] = useState('')
  const matches = data?.review.filter(row => [row.company,row.isin,row.reason].join(' ').toLowerCase().includes(query.trim().toLowerCase()))
  return <section className={card}>
    <CardHead title="Exchange data checks" subtitle="Review missing history, provider quote gaps and provisional sector labels.">
      <button type="button" className={secondary} disabled={!matches?.length} onClick={() => exportCsv('ripplerisk-data-review', [
        ['ISIN', 'Company', 'Review reason'], ...(matches ?? []).map(r => [r.isin,r.company,r.reason]),
      ])}>Export review list</button>
    </CardHead>
    <div className="grid gap-3 px-5 pb-5 text-sm">
      {data ? <>
        <p>{data.invalid_prices} invalid stored price rows · {data.duplicate_quote_keys} duplicated venue/date/ISIN keys</p>
        {Object.entries(data.venues).map(([name, v]) => <p key={name}>{name} · {v.as_of} · {v.traded.toLocaleString('en-IN')} traded out of {v.listed.toLocaleString('en-IN')} active listings · {v.no_close.toLocaleString('en-IN')} without a close</p>)}
        {data.provider_audit && <div className="grid gap-2 rounded-lg bg-depth p-3"><h3 className="font-semibold">Kotak Neo quote coverage audit</h3><p className="text-muted">Checked {new Date(data.provider_audit.file_modified*1000).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})} IST</p>{Object.entries(data.provider_audit.venues).map(([venue,v])=><div key={venue}><p>{venue} · {v.quotes.toLocaleString()} / {v.checked.toLocaleString()} priced ({(100*v.quotes/v.checked).toFixed(2)}%) · {v.unmapped} unmapped · {v.no_price} without a positive price · {v.failed} failed requests</p><p className="text-muted">{v.latest_quote_date ? `${v.latest_date_quotes.toLocaleString()} timestamps on ${v.latest_quote_date} · ${(v.quotes-v.latest_date_quotes-v.undated_quotes).toLocaleString()} older · ${v.undated_quotes} undated` : 'No dated quotes in this audit'}</p></div>)}</div>}
        <label className="grid max-w-sm gap-1">Find a record to review<input className={control} type="search" value={query} onChange={e => setQuery(e.target.value)} /></label>
        <p>{matches?.length ?? 0} issues match · showing up to 20</p>
        {matches?.slice(0,20).map(row => <p key={row.isin + row.reason}>{row.company} · {row.isin} · {row.reason}</p>)}
      </> : <p role={error ? 'alert' : 'status'}>{error || 'Checking the archive…'}</p>}
    </div>
  </section>
}
