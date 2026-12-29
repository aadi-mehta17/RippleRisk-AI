import { ProviderQuotes } from './ProviderTools'
import { useState } from "react";
import { ArrowUpRight, Activity, Database, Layers, TrendingUp } from "lucide-react";
import { card, CardHead, control, primary, secondary, Metric, Badge } from "./dashboard-ui";
import { Sparkline, StockTable, type TableActions } from "./MarketDirectory";
import { quoteMoney } from "./market-service";
import type { Exchange } from "./contracts";
import {
  equity,
  money,
  percent,
  sum,
  useData,
  type Filing,
  type Coverage,
  type Equity,
  type Holdings,
  type Point,
} from "./local";

export const panel = card + " p-5 grid gap-4 content-start grid-cols-1";
export const row = "flex flex-wrap items-center gap-3";
export const link = "text-primary font-semibold hover:underline text-left";
export function Line({ points, label }: { points: Point[]; label: string }) {
  const [at, set] = useState<number>();
  if (points.length < 2)
    return <p>No shared history for this selection. Check the latest trade date for each stock.</p>;
  const vals = points.map((p) => p.close),
    min = Math.min(...vals),
    max = Math.max(...vals);
  const i = at === undefined ? points.length - 1 : Math.min(at, points.length - 1);
  const x = (n: number) => (n * 660) / (vals.length - 1),
    y = (v: number) => 172 - ((v - min) * 160) / (max - min || 1);
  const line = vals.map((v, k) => x(k) + "," + y(v)).join(" ");
  return (
    <div className="min-w-0 p-5 pt-0">
      <p className="text-sm text-muted">
        {points[i].day} · {label}
      </p>
      <div className="text-2xl font-semibold">
        {quoteMoney(vals[i])}{" "}
        <span className="text-sm text-muted">
          {percent(vals[0] ? vals[i] / vals[0] - 1 : null)} since start
        </span>
      </div>
      <svg
        onPointerMove={(e) => {
          const b = e.currentTarget.getBoundingClientRect();
          if (e.pointerType !== 'touch') set(Math.max(0, Math.min(vals.length - 1, Math.round(((e.clientX - b.left) / b.width) * (vals.length - 1)))));
        }}
        onPointerDown={(e) => {
          const b = e.currentTarget.getBoundingClientRect();
          set(Math.max(0, Math.min(vals.length - 1, Math.round(((e.clientX - b.left) / b.width) * (vals.length - 1)))));
        }}
        onPointerLeave={(e) => { if (e.pointerType !== 'touch') set(undefined); }}
        className="w-full h-48 text-primary"
        role="img"
        aria-label={label}
        viewBox="0 0 660 190"
        preserveAspectRatio="none"
      >
        {[12, 52, 92, 132, 172].map((v) => (
          <path
            key={v}
            d={"M0 " + v + "h660"}
            stroke="currentColor"
            opacity=".13"
            strokeDasharray="4 4"
          />
        ))}
        <polygon points={"0,185 " + line + " 660,185"} fill="currentColor" opacity=".09" />
        <polyline
          points={line}
          fill="none"
          stroke="currentColor"
          strokeWidth="2.5"
          vectorEffect="non-scaling-stroke"
        />
        <circle cx={x(i)} cy={y(vals[i])} r="4" fill="currentColor" />
      </svg>
      <div className="flex justify-between text-xs text-muted">
        <span>{points[0].day}</span>
        <span>{points.at(-1)?.day}</span>
      </div>
      <input
        className="w-full accent-primary"
        aria-label="Inspect a date"
        aria-valuetext={`${points[i].day}: ${quoteMoney(vals[i])}`}
        type="range"
        min="0"
        max={vals.length - 1}
        value={i}
        onChange={(e) => set(+e.target.value)}
      />
    </div>
  );
}
const palette = ["#20856e", "#8875bc", "#4c84b4", "#d59643", "#91a04d", "#77979c"];
export function Overview({
  stocks,
  c,
  h,
  inspect,
  open,
}: {
  stocks: Equity[];
  c: Coverage;
  h: Holdings;
  inspect: (s: Equity) => void;
  open: (hash: string) => void;
}) {
  const [period, choose] = useState(20);
  const held = stocks.filter((s) => s.id in h);
  const invest = held.length > 0,
    total = sum(Object.values(h));
  const values = new Map<string, number>();
  for (const s of invest ? held : stocks)
    values.set(s.sector, (values.get(s.sector) || 0) + (invest ? h[s.id] : 1));
  const sorted = [...values].sort((a, b) => b[1] - a[1]);
  const groups = sorted.slice(0, 5);
  if (sorted.length > 5) groups.push(["Other sectors", sum(sorted.slice(5).map((a) => a[1]))]);
  let angle = 0;
  const slices = groups.map(([, v], i) => {
    const prev = angle;
    angle += (100 * v) / (invest ? total : stocks.length);
    return palette[i] + " " + prev + "% " + angle + "%";
  });
  const movers = stocks
    .filter((s) => s.move != null)
    .sort((a, b) => Math.abs(b.move!) - Math.abs(a.move!));
  const up = movers.filter((s) => s.move! > 0).length,
    down = movers.filter((s) => s.move! < 0).length;
  const leaders = stocks
    .filter((s) => s.volume !== null)
    .sort((a, b) => b.volume! - a.volume!)
    .slice(0, 6);
  const { data, error } = useData<{ points: Point[] }>(
    invest || !leaders.length
      ? ""
      : "stocks/" + leaders[0]?.id + "/history?series=" + (leaders[0]?.quotes.NSE ? "NSE" : "BSE"),
  );
  const history = useData<{ points: Point[] }>(
    invest ? "workbook/history" : "",
    JSON.stringify({ holdings: h }),
  );
  const series = invest ? history.data : data;
  return (
    <>
      <section className="grid gap-3 sm:grid-cols-2 min-[72rem]:grid-cols-[1.25fr_1fr_1fr_1fr]">
        <button
          className="rounded-xl bg-ocean p-5 text-left text-white"
          onClick={() => open(invest ? "my-portfolio" : "companies")}
        >
          <p className="text-sm text-mist">
            {invest ? "Portfolio value at saved closes" : "Active equities"}
          </p>
          <strong className="block my-2 text-3xl">
            {invest ? money(total) : stocks.length.toLocaleString("en-IN")}
          </strong>
          <span className="text-sm text-mist">
            {invest ? held.length + " holdings" : "Explore NSE and BSE"} ↗
          </span>
        </button>
        <Metric
          icon={TrendingUp}
          label="Advances"
          value={up.toLocaleString("en-IN")}
          detail="Above previous close"
        />
        <Metric
          icon={Activity}
          label="Declines"
          value={down.toLocaleString("en-IN")}
          detail={
            movers.length -
            up -
            down +
            " flat · " +
            (c.latest_session - movers.length) +
            " missing prior"
          }
        />
        <Metric
          icon={Layers}
          label="Latest session"
          value={c.latest_session.toLocaleString("en-IN")}
          detail={c.end + " · Traded equities"}
        />
      </section>
      <section className={card}>
        <CardHead
          title="Most traded"
          subtitle="By share volume · NSE preferred where both exchanges traded"
        >
          <button className={link} onClick={() => open("stock-screener")}>
            View screener ↗
          </button>
        </CardHead>
        <div className="grid grid-cols-2 border-t border-line sm:grid-cols-3 min-[72rem]:grid-cols-6">
          {leaders.map((s) => (
            <button
              onClick={() => inspect(s)}
              key={s.id}
              className="text-left p-4 border-r border-line hover:bg-depth min-w-0"
            >
              <p className="truncate text-sm text-muted">{s.symbol}</p>
              <strong>{quoteMoney(s.price!)}</strong>
              <p className={s.move == null ? "text-muted" : s.move < 0 ? "text-risk" : "text-gain"}>
                {percent(s.move)}
              </p>
              <Sparkline values={s.trend} negative={(s.move || 0) < 0} />
            </button>
          ))}
        </div>
      </section>
      <section className="grid gap-4 min-[72rem]:grid-cols-[1.6fr_1fr]">
        <article className={card}>
          <CardHead
            title={
              invest ? "Portfolio history" : (leaders[0]?.symbol || "Security") + " · Price history"
            }
            subtitle={
              invest
                ? "Current INR amounts scaled back using unadjusted closes"
                : "Most traded security · Unadjusted close"
            }
          >
            {[5, 20, 60, 137].map((n) => (
              <button
                key={n}
                aria-pressed={period === n}
                className={secondary + " px-2"}
                onClick={() => choose(n)}
              >
                {n === 137 ? "All" : n + "D"}
              </button>
            ))}
          </CardHead>
          {series ? (
            <Line
              key={period}
              points={series.points.slice(-period)}
              label={invest ? "Illustrative historical value" : "Close"}
            />
          ) : (
            <p className="p-5">
              {history.error ||
                error ||
                (!invest && !leaders.length ? "No current prices." : "Loading history…")}
            </p>
          )}
        </article>
        <article className={card}>
          <CardHead
            title={invest ? "Sector allocation" : "Sector mix"}
            subtitle={invest ? "By entered holding value" : "Share of active securities"}
          />
          <div className="flex flex-wrap items-center justify-center gap-6 p-5">
            <div
              style={{ background: "conic-gradient(" + slices.join(",") + ")" }}
              className="size-40 rounded-full grid place-items-center"
            >
              <div className="rounded-full size-32 grid place-content-center text-center bg-surface">
                <strong className="text-2xl">{values.size}</strong>sectors
              </div>
            </div>
            <div className="grid gap-3 grow text-sm">
              {groups.map(([k, v], i) => (
                <div key={k} className="flex gap-2 items-center wrap-anywhere">
                  <span className="size-2.5 rounded-full" style={{ background: palette[i] }} />
                  {k}
                  <b className="ml-auto">{percent(v / (invest ? total : stocks.length))}</b>
                </div>
              ))}
            </div>
          </div>
        </article>
      </section>
      <section className={panel}>
        <h2 className="text-xl font-semibold">Largest one-session moves</h2>
        <p>Unadjusted closes can reflect corporate actions. Missing comparisons are excluded.</p>
        {movers.slice(0, 5).map((s) => (
          <button
            className="flex justify-between gap-3 py-2 border-t border-line text-left"
            key={s.id}
            onClick={() => inspect(s)}
          >
            {s.name}
            <strong className={s.move! < 0 ? "text-risk" : "text-gain"}>{percent(s.move)}</strong>
          </button>
        ))}
      </section>
    </>
  );
}

function CorporateActions({ isin }: { isin: string }) {
  const { data, error } = useData<{items: { venue: string; ex_date: string; purpose: string; source: string }[]; recorded_ranges?: Record<string,{earliest_ex_date:string; latest_ex_date:string; records:number}>}>(
    'market/corporate-actions?' + new URLSearchParams({ isin }),
  )
  return <section className={panel}>
    <h2 className="text-xl font-semibold">Corporate actions</h2>
    <p className="text-sm text-muted">Ex-dates come from imported exchange calendars. The raw price series preserves the exchange closes.</p>
    {!!Object.keys(data?.recorded_ranges ?? {}).length && <p className="text-sm text-muted">Calendar records · {Object.entries(data?.recorded_ranges ?? {}).map(([venue,r])=>`${venue} ${r.earliest_ex_date} to ${r.latest_ex_date}`).join(' · ')}. Dates outside these ranges may be incomplete.</p>}
    {data ? data.items.length ? data.items.map((action, index) => <p key={index} className="text-sm">
      {action.ex_date} · {action.venue} · {action.purpose} · <a className={link} href={action.source} target="_blank" rel="noopener noreferrer">Exchange calendar ↗</a>
    </p>) : <p className="text-sm">No calendar entries are loaded for this ISIN. Corporate-action filings may be available below.</p> : <p className="text-sm" role={error ? 'alert' : 'status'}>{error || 'Checking the local calendar…'}</p>}
  </section>
}

export function Details({
  s,
  actions,
  predict,
  add,
  back,
  initialVenue,
  showProviderQuotes,
}: {
  s: Equity;
  actions: TableActions;
  predict?: () => void;
  add?: () => void;
  back?: () => void;
  initialVenue?: Exchange;
  showProviderQuotes?: boolean;
}) {
  const [venue, set] = useState<string>(
    initialVenue && s.exchanges.includes(initialVenue) ? initialVenue : s.quoteVenue ?? s.exchanges[0],
  );
  const { data, error } = useData<{ points: Point[] }>(
    "stocks/" + s.id + "/history?series=" + venue,
  );
  return (
    <>
      <section className={panel}>
        <div className={row}>
          <Badge>{s.symbol}</Badge>
          {s.id} · {s.sector} · {s.industry}
        </div>
        <p>
          Sector source · {s.sector_source} · Last trade in archive ·{" "}
          {s.last_trade || "Unavailable"}
          {s.sector_evidence?.startsWith("https://") && <> · <a href={s.sector_evidence} target="_blank" rel="noopener noreferrer" className="font-medium text-primary underline underline-offset-2">View sector evidence</a></>}
        </p>
        <div className={row}>
          {back && <button className={secondary} onClick={back}>Back to list</button>}
          {add && <button className={primary} onClick={add}>Add to portfolio</button>}
          <button className={secondary} onClick={() => actions.toggleWatch(s.id)}>
            {actions.watch.includes(s.id) ? "Remove from watchlist" : "Add to watchlist"}
          </button>
          {predict && s.simulation === 1 && (
            <button className={secondary} onClick={predict}>
              View research
            </button>
          )}
        </div>
      </section>
      <section className={card}>
        <CardHead
          title="Closing prices"
          subtitle={
            venue === "adjusted"
              ? "Adjusted research sample · 2019–25"
              : "Unadjusted exchange prices · INR"
          }
        >
          {[...s.exchanges, ...(s.simulation ? ["adjusted"] : [])].map((v) => (
            <button className={secondary} aria-pressed={venue === v} key={v} onClick={() => set(v)}>
              {v}
            </button>
          ))}
        </CardHead>
        {data ? (
          <Line points={data.points} label="Close" />
        ) : (
          <p className="p-4">{error || "Loading prices…"}</p>
        )}
        {(venue === 'NSE' || venue === 'BSE') && <div className="grid gap-2 border-t border-line px-5 py-4 text-sm sm:grid-cols-2"><p>60-session annualized raw volatility <strong>{s.quotes[venue]?.raw_volatility60 == null ? 'Unavailable' : percent(s.quotes[venue]!.raw_volatility60!)}</strong></p><p>60-session raw maximum drawdown <strong>{s.quotes[venue]?.raw_drawdown60 == null ? 'Unavailable' : percent(s.quotes[venue]!.raw_drawdown60!)}</strong></p><p className="text-muted sm:col-span-2">Requires all 61 closing prices. Corporate actions can affect these descriptive measures.</p></div>}
      </section>
      {showProviderQuotes && (venue === "NSE" || venue === "BSE") && <ProviderQuotes key={venue} isin={s.id} venue={venue} />}
      {showProviderQuotes === false && <section className={panel}><h2 className="text-xl font-semibold">Live quotes unavailable</h2><p>No quote provider is configured for this dashboard. The chart and portfolio valuation use saved closing prices, not live market prices.</p></section>}
      <CorporateActions isin={s.id} />
      <Filings isin={s.id} />
    </>
  );
}

export function Filings({ isin = "" }: { isin?: string }) {
  const [offset, page] = useState(0),
    [venue, set] = useState(""),
    [tone, filter] = useState(""),
    [event, setEvent] = useState(""),
    [query, setQuery] = useState("");
  const params = new URLSearchParams({ offset: String(offset), limit: "20" });
  if (isin) params.set("isin", isin);
  if (venue) params.set("venue", venue);
  if (tone) params.set("tone", tone);
  if (event) params.set("event", event);
  if (query.trim()) params.set("q", query.trim());
  const { data, error } = useData<{ items: Filing[]; total: number }>("market/news?" + params);
  return (
    <section className={panel}>
      <h2 className="font-semibold text-xl">Exchange announcements</h2>
      <p>Tags reflect filing wording. Observed raw close changes show the surrounding trading session when available. Corporate actions and wider market moves can affect the result.</p>
      <div className={row}>
        <input aria-label="Search announcements" className={control} type="search" placeholder="Search company or filing" value={query} maxLength={120} onChange={e=>{setQuery(e.target.value);page(0)}} />
        <select
          aria-label="Exchange"
          className={control}
          value={venue}
          onChange={(e) => {
            set(e.target.value);
            page(0);
          }}
        >
          <option value="">Both exchanges</option>
          <option>NSE</option>
          <option>BSE</option>
        </select>
        <select
          aria-label="Wording"
          className={control}
          value={tone}
          onChange={(e) => {
            filter(e.target.value);
            page(0);
          }}
        >
          <option value="">All labels</option>
          {["Neutral", "Favourable", "Adverse", "Unclear"].map((t) => (
            <option key={t}>{t}</option>
          ))}
        </select>
        <select aria-label="Filing event" className={control} value={event} onChange={e => { setEvent(e.target.value); page(0); }}>
          <option value="">All filing events</option>
          {["Operational disruption", "Cyber incident", "Credit event", "Credit improvement", "New business", "Operations resumed", "Financial results",
            "Corporate action", "Management", "Meeting", "Trading window", "Compliance", "Other"].map(kind =>
            <option key={kind}>{kind}</option>)}
        </select>
      </div>
      {data ? (
        <>
          <p>{data.total} matched filings</p>
          {data.items.map((f, i) => (
            <a
              href={f.url}
              rel="noopener noreferrer"
              target="_blank"
              key={i}
              className="border-t border-line pt-3 hover:text-primary"
            >
              <strong>{f.company} ↗</strong>
              <p className="text-sm">
                {f.venue} · {f.date.replace("T", " ")} · {f.event} · {f.tone}
              </p>
              {f.excerpt && <p className="text-sm text-muted line-clamp-3">{f.excerpt}</p>}
              {f.observed_change && <p className="text-sm text-muted">Observed close change {percent(f.observed_change.return)} · {f.observed_change.from} to {f.observed_change.to}</p>}
            </a>
          ))}
          <div className={row}>
            <button className={secondary} disabled={!offset} onClick={() => page(offset - 20)}>
              Previous
            </button>
            <button
              className={secondary}
              disabled={offset + 20 >= data.total}
              onClick={() => page(offset + 20)}
            >
              Next
            </button>
          </div>
        </>
      ) : (
        error || "Loading…"
      )}
    </section>
  );
}

export function Screen({
  stocks,
  actions,
  compare,
  heat,
  coverage,
}: {
  stocks: Equity[];
  actions: TableActions;
  compare: string[];
  heat: boolean;
  coverage?: Coverage;
}) {
  const [venue, set] = useState<Exchange>("NSE"),
    [period, choose] = useState<"move" | "week" | "month">("move"),
    [sector, filter] = useState(""),
    [minimum, volume] = useState(0);
  const list = stocks
    .filter((s) => s.quotes[venue] && s.quotes[venue]!.volume >= minimum)
    .map((s) => ({ ...equity(s, venue), move: s.quotes[venue]![period] }));
  const sectors = new Map<string, number[]>();
  for (const s of list) {
    if (!sectors.has(s.sector)) sectors.set(s.sector, []);
    if (s.move !== null) sectors.get(s.sector)!.push(s.move);
  }
  return (
    <>
      <section className={panel}>
        <div className={row}>
          {(["NSE", "BSE"] as const).map((v) => (
            <button
              key={v}
              className={secondary}
              aria-pressed={venue === v}
              onClick={() => {
                set(v);
                filter("");
              }}
            >
              {v}
            </button>
          ))}
          <select
            className={control}
            aria-label="Change period"
            value={period}
            onChange={(e) => choose(e.target.value as typeof period)}
          >
            <option value="move">1 session</option>
            <option value="week">5 sessions</option>
            <option value="month">20 sessions</option>
          </select>
          <label>
            Minimum volume{" "}
            <input
              className={control + " w-32"}
              type="number"
              min="0"
              value={minimum}
              onChange={(e) => {
                volume(Math.max(0, +e.target.value));
                filter("");
              }}
            />
          </label>
          <select
            className={control}
            aria-label="Sector"
            value={sector}
            onChange={(e) => filter(e.target.value)}
          >
            <option value="">All sectors</option>
            {[...sectors.keys()].sort().map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </div>
        <p>
          {coverage && <>{venue} · {coverage.venue_end[venue]} · </>}Unadjusted returns · Select a sector for the underlying securities. Missing comparisons
          stay blank.
        </p>
      </section>
      {heat && (
        <div className="grid gap-2 grid-cols-2 md:grid-cols-4">
          {[...sectors].map(([name, x]) => {
            x.sort((a, b) => a - b);
            const n = x.length,
              m = n ? (x[Math.floor((n - 1) / 2)] + x[Math.floor(n / 2)]) / 2 : null;
            return (
              <button
                key={name}
                aria-pressed={name === sector}
                onClick={() => filter(name === sector ? "" : name)}
                className={`rounded-xl p-4 text-left ${sector === name ? "ring-2 ring-primary" : ""} ${!m ? "bg-depth" : m > 0 ? "bg-gain-bg text-gain" : "bg-risk-bg text-risk"}`}
              >
                {name}
                <strong className="block text-xl">{percent(m)}</strong>Median · {n} stocks
              </button>
            );
          })}
        </div>
      )}
      <StockTable
        stocks={list.filter((s) => !sector || s.sector === sector)}
        actions={actions}
        compare={compare}
        label={sector || venue + " securities"}
        source={coverage ? venue + " · " + coverage.venue_end[venue] + " · Unadjusted closes" : undefined}
      />
    </>
  );
}

