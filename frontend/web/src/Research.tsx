import { useState } from "react";
import { control, primary, secondary, Metric, Badge, TableScroll } from "./dashboard-ui";
import { Activity, ChartLine, Shield } from "lucide-react";
import { panel, row, link, Line } from "./Markets";
import { money, percent, useData, download, request, type Holdings, type Equity } from "./local";
import { exportCsv } from "./MarketDirectory";
import type { Page } from "./Workspace";

type Edge = {
  customer: string;
  supplier: string;
  share: number | null;
  segment: string;
  period: string;
  url: string;
  relationship: string;
};
type Trace = {
  linked_supplier_value: number
  holdings: { isin: string; symbol: string; value: number; status: string; paths: Edge[][] }[]
  shared_customers: { customer: string; suppliers: string[]; holding_value: number }[]
  interpretation: string
}

function TraceHoldings({ edges, stocks, holdings }: { edges: Edge[]; stocks: Equity[]; holdings: Holdings }) {
  const customers = new Set(edges.map(edge => edge.customer))
  const sources = stocks.filter(stock => customers.has(stock.nse || stock.id))
  const [source, setSource] = useState('')
  const [depth, setDepth] = useState(1)
  const [result, setResult] = useState<Trace>()
  const [issue, setIssue] = useState('')
  const [busy, setBusy] = useState(false)
  const selected = sources.find(stock => stock.id === source) ?? sources[0]
  return <section className={panel}>
    <h2 className="text-xl font-semibold">Trace portfolio connections</h2>
    <p>Follow disclosed customer-to-supplier links to see which holdings are connected to the selected customer.</p>
    {!Object.keys(holdings).length || !selected ? <p>Build an exchange portfolio with saved prices to trace its holdings.</p> :
      <form className={row} onSubmit={async event => {
        event.preventDefault()
        setBusy(true)
        setIssue('')
        setResult(undefined)
        try { setResult(await request<Trace>('portfolio/connections',{source:selected.id,depth,holdings})) }
        catch (error) { setIssue(error instanceof Error ? error.message : 'Unable to trace this portfolio.') }
        finally { setBusy(false) }
      }}>
        <select className={control} aria-label="Mapped customer" disabled={busy} value={selected.id} onChange={e => { setSource(e.target.value); setResult(undefined); }}>
          {sources.map(stock => <option key={stock.id} value={stock.id}>{stock.symbol} · {stock.name}</option>)}
        </select>
        <select className={control} aria-label="Supplier levels" disabled={busy} value={depth} onChange={e => { setDepth(+e.target.value); setResult(undefined); }}>
          <option value={1}>Direct suppliers</option><option value={2}>Up to two supplier levels</option>
        </select>
        <button className={primary} disabled={busy}>{busy ? 'Tracing…' : 'Trace connections'}</button>
      </form>}
    {issue && <p className="text-risk" role="alert">{issue}</p>}
    {result && <div className="grid gap-3 border-t border-line pt-4">
      <p><strong>{money(result.linked_supplier_value)}</strong> in connected supplier holdings.</p>
      <p className="text-sm text-muted">{result.interpretation}</p>
      {result.holdings.map(holding => <div key={holding.isin} className="rounded-lg bg-depth p-3 text-sm">
        <strong>{holding.symbol} · {holding.status.replaceAll('_',' ')} · {money(holding.value)}</strong>
        {holding.paths.map((path, index) => <p key={index}>{path.map((edge, i) => <span key={i}>
          {i > 0 && ' → '}<a className={link} href={edge.url} target="_blank" rel="noopener noreferrer">{edge.customer} to {edge.supplier} ({edge.period})</a>
        </span>)}</p>)}
      </div>)}
      {result.shared_customers.map(item => <p key={item.customer} className="text-sm">{item.customer} is shared by {item.suppliers.join(', ')} · {money(item.holding_value)} combined.</p>)}
    </div>}
  </section>
}

export function Network({ stocks = [], holdings = {} }: { stocks?: Equity[]; holdings?: Holdings }) {
  const [q, set] = useState("");
  const { data, error } = useData<Edge[]>("relationships?dataset=disclosed");
  const labels=new Map(stocks.map(stock => [stock.nse || stock.id,stock.symbol]));
  const matches = data?.filter((e) =>
    [e.customer, e.supplier, labels.get(e.customer), labels.get(e.supplier), e.segment].join(" ").toLowerCase().includes(q.toLowerCase()),
  );
  return (
    <div className="grid gap-4">
    {data && <TraceHoldings edges={data} stocks={stocks} holdings={holdings} />}
    <section className={panel}>
      <p>
        Historical disclosures · Arrows point from customer to supplier. Missing shares indicate
        unknown exposure.
      </p>
      <input
        aria-label="Filter network"
        placeholder="Customer, supplier or business area"
        className={control}
        value={q}
        onChange={(e) => set(e.target.value)}
      />
      {matches ? (
        <>
          <b>{matches.length} disclosed links</b>
          {matches.map((e, i) => (
            <div key={i} className="border-t border-line pt-3 grid gap-2 md:grid-cols-2">
              <div>
                <strong>
                  {labels.get(e.customer) || e.customer} → {labels.get(e.supplier) || e.supplier}
                </strong>
                <p>
                  {e.segment} · {e.relationship}
                </p>
              </div>
              <div>
                Historical share · {e.share == null ? "Unknown" : percent(e.share)}
                <br />
                <a className={link} target="_blank" rel="noopener noreferrer" href={e.url}>
                  {e.period} disclosure ↗
                </a>
              </div>
            </div>
          ))}
        </>
      ) : (
        error || "Loading…"
      )}
    </section>
    </div>
  );
}

type Model = {
  test: Record<string, { brier: number; average_precision: number; alerts: number }>;
  selected: string;
  target: string;
  symbols: number;
  test_rows: number;
  dates: number;
  review_budget?: {
    fraction: number;
    reviewed: number;
    results: Record<string, { precision: number; event_capture: number | null }>;
  };
  brier_gain: { block_dates: number; percentile_95: number[] }[];
};
type Challenger = { selected: string; status: string; checkpoint?: { as_of: string; available_sessions: number; required_sessions: number; result: { outcome_date: string; brier: number; challenger?: { brier: number } } | null }; validation: Record<string, number>; test: Record<string, { brier: number; average_precision: number; calibration_error: number; calibration: { count: number; predicted: number; observed: number }[] }>; interval: { block_dates: number; percentile_95: number[] } };

function ChallengerEvaluation() {
  const {data, error}=useData<Challenger>('models/challenger');
  if (!data) return <section className={panel}><p>{error || 'Loading model comparison…'}</p></section>;
  const names: Record<string,string> = { constant:'Historical base rate', tracking:'Tracking volatility', regime:'Market regime', regime_relative:'Market regime + relative signals', regime_nonlinear:'Nonlinear relative signals', regime_recent:'Recent-outcome weighting' };
  return <section className={panel}><h2 className="text-xl font-semibold">Market-regime model comparison</h2><p className="text-sm text-muted">2021–25 date-purged validation · Reviewed 2026 outcomes</p><div className="table-scroll overflow-auto" role="region" aria-label="Market regime comparison" tabIndex={0}><table className="w-full text-left text-sm"><thead><tr>{['Model','Validation Brier','2026 Brier','Average precision','Calibration error'].map(label=><th key={label} className="p-3">{label}</th>)}</tr></thead><tbody>{Object.entries(data.test).map(([name,m])=><tr key={name} className="border-t border-line"><td className="p-3">{names[name] || name} {name===data.selected && <Badge>Validation winner</Badge>}</td><td>{data.validation[name].toFixed(5)}</td><td>{m.brier.toFixed(5)}</td><td>{percent(m.average_precision)}</td><td>{percent(m.calibration_error)}</td></tr>)}</tbody></table></div><h3 className="font-semibold">Probability calibration</h3><div className="grid gap-2">{data.test[data.selected].calibration.map(b=><div key={b.predicted} className="grid grid-cols-[6rem_1fr_5rem] items-center gap-2 text-sm"><span>{percent(b.predicted)} predicted</span><div className="h-3 rounded bg-depth"><div className="h-full rounded bg-primary" style={{width:`${100*b.observed}%`}} /></div><span>{percent(b.observed)} observed</span></div>)}</div><p className="text-sm text-muted">{data.interval.block_dates}-session 95% range for improvement versus tracking · {data.interval.percentile_95.map(n=>n.toFixed(5)).join(' to ')}. {data.status}</p>{data.checkpoint && <div className="rounded-lg bg-depth p-3 text-sm"><h3 className="font-semibold">Independent forward evaluation</h3><p>Frozen {data.checkpoint.as_of} · {Math.min(data.checkpoint.available_sessions,data.checkpoint.required_sessions)} / {data.checkpoint.required_sessions} required NSE sessions available.</p>{data.checkpoint.result ? <p>Outcome {data.checkpoint.result.outcome_date} · Tracking Brier {data.checkpoint.result.brier.toFixed(5)}{data.checkpoint.result.challenger ? ` · Challenger Brier ${data.checkpoint.result.challenger.brier.toFixed(5)}` : ""}</p> : <p className="text-muted">Automatic review awaits the verified adjusted price panel.</p>}</div>}</section>;
}
export function Research({
  stocks,
  id,
  predict,
}: {
  stocks: Equity[];
  id: string;
  predict: boolean;
}) {
  const eligible = stocks.filter((s) => s.simulation);
  const [key, set] = useState(eligible.find((s) => s.id === id)?.id || eligible[0]?.id);
  const { data: m, error } = useData<Model>("models/multi-sector");
  const { data: r, error: issue } = useData<{
    score: number;
    inputs: { tracking60: number };
    as_of: string;
  }>(predict && key ? "stocks/" + key + "/explanation" : "");
  return (
    <>
      {predict && (
        <section className={panel}>
          <label className="min-w-0">
            Research universe{" "}
            <select value={key} onChange={(e) => set(e.target.value)} className={control}>
              {eligible.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.symbol} · {s.name}
                </option>
              ))}
            </select>
          </label>
          {r ? (
            <>
              <Badge tone="amber">Historical estimate · {r.as_of}</Badge>
              <strong className="text-4xl">{percent(r.score)}</strong>
              <p>
                Estimated chance of trailing the average of the other 217 stocks by more than five
                percentage points over the next 20 trading sessions.
              </p>
              <p>Model input · 60-session relative volatility of {percent(r.inputs.tracking60)}</p>
            </>
          ) : (
            issue || "Loading estimate…"
          )}
        </section>
      )}
      <section className={panel}>
        {m ? (
          <>
            <h2 className="text-xl font-semibold">2026 evaluation · {m.symbols} stocks</h2>
            <p>
              {m.test_rows.toLocaleString()} observations across {m.dates} dates. Lower Brier scores
              mean less probability error. Higher average precision means better ranking.
            </p>
            <TableScroll label="Historical model evaluation">
              <table className="w-full text-left">
                <thead>
                  <tr>
                    {["Model", "Brier", "Average precision", "Alerts at 50%"].map((v) => (
                      <th className="p-3" key={v}>
                        {v}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(m.test).map(([k, v]) => (
                    <tr key={k} className="border-t border-line">
                      <td className="p-3">
                        {k} {m.selected === k && <Badge>Selected</Badge>}
                      </td>
                      <td>{v.brier.toFixed(5)}</td>
                      <td>{percent(v.average_precision)}</td>
                      <td>{v.alerts}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </TableScroll>
            <p>
              The tracking model won 2021–25 validation. Overlapping windows and the selection of
              surviving companies limit confidence. The longer bootstrap interval includes zero.
            </p>
            {m.review_budget && <div className="rounded-lg bg-depth p-4 text-sm">
              <h3 className="font-semibold">Fixed research review budget</h3>
              <p className="mt-1">Reviewing the highest-ranked {percent(m.review_budget.fraction)} of stocks each session gave
                {' '}{percent(m.review_budget.results[m.selected].precision)} precision, compared with
                {' '}{percent(m.review_budget.results.constant.precision)} for an unranked selection.</p>
              <p className="mt-1 text-muted">Ties receive equal weight. This is an offline ranking check over {m.review_budget.reviewed.toLocaleString()} review slots.</p>
            </div>}
            {m.brier_gain.map((g) => (
              <p key={g.block_dates}>
                {g.block_dates}-session blocks · 95% range for error reduction vs constant rate ·{" "}
                {g.percentile_95.map((x) => x.toFixed(5)).join(" to ")}
              </p>
            ))}
          </>
        ) : (
          error || "Loading study…"
        )}
      </section>
      {!predict && <ChallengerEvaluation />}
    </>
  );
}

type Shock = {
  downside?: Record<
    string,
    {
      loss_frequency: number;
      loss_p95_inr: number;
      worst_5_mean_loss_inr: number;
      median_max_drawdown: number;
    }
  >;
  loss: number;
  remaining: number;
  initial: number;
  loss_by_isin: Holdings;
  stressed_percentiles?: Record<string, number[]>;
  baseline_median?: number[];
};
type Analysis = {
  comparison: Record<
    string,
    {
      weights: Holdings;
      evaluation: { total_return: number; annual_volatility: number; max_drawdown: number; historical_var95?: number; historical_es95?: number; tail_observations?: number };
    }
  >;
  note: string;
  turnover: number;
};
export function Workbench({
  page,
  h,
  stocks,
  go,
}: {
  page: Page;
  h: Holdings;
  stocks: Equity[];
  go: (p: Page) => void;
}) {
  const ids = Object.keys(h),
    held = stocks.filter((s) => ids.includes(s.id)),
    unsupported = held.filter((s) => !s.simulation);
  const [source, set] = useState(ids[0]),
    [shock, change] = useState("10"),
    [days, duration] = useState("20"),
    [paths, runs] = useState("1000");
  const [mode, select] = useState("price_drop"),
    [cap, limit] = useState(String(Math.max(35, Math.ceil(100 / (ids.length || 1)))));
  const [result, show] = useState<Shock>(),
    [analysis, compare] = useState<Analysis>(),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  const mc = page === "Monte Carlo" || page === "Analytics",
    allocation = page === "Portfolio Analysis" || page === "Reports";
  const edges = useData<Edge[]>(mode === "production_cut" ? "relationships" : "");
  const sources =
    mode === "production_cut"
      ? stocks.filter((s) => edges.data?.some((e) => e.customer === s.nse))
      : held;
  const issuer = sources.find((s) => s.id === source) ?? sources[0];
  const symbol = (id: string) => held.find((s) => s.id === id)?.symbol || id;
  async function run(pdf = false) {
    fail("");
    wait(true);
    try {
      const body = { holdings: h, cap: Number(cap) / 100 };
      if (pdf) download(await request<Blob>("reports/portfolio", body), "RippleRisk-portfolio.pdf");
      else if (allocation) compare(await request<Analysis>("portfolio/analyze", body));
      else
        show(
          await request<Shock>(mc ? "simulate/monte-carlo" : "simulate/shock", {
            source: issuer.id,
            mode,
            shock_pct: Number(shock),
            holdings: h,
            ...(mc ? { days: Number(days), paths: Number(paths) } : {}),
          }),
        );
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  }
  const blocked =
    !ids.length || (allocation && ids.length < 2) || ((allocation || mc) && unsupported.length > 0);
  const path = result?.stressed_percentiles;
  return (
    <>
      <section className={panel}>
        <div className={row}>
          <button className={secondary} onClick={() => go("My Portfolio")}>
            Edit holdings
          </button>
          {(["Simulator", "Monte Carlo", "Portfolio Analysis", "Reports"] as Page[])
            .filter((p) => p !== page)
            .map((p) => (
              <button className={secondary} key={p} onClick={() => go(p)}>
                {p}
              </button>
            ))}
        </div>
        {page === "Analytics" && (
          <p>
            Compare downside risk with and without the selected shock over the same simulated paths.
          </p>
        )}
        {blocked ? (
          <p>
            {unsupported.length && (allocation || mc)
              ? "Adjusted history unavailable for " +
                unsupported.map((s) => s.symbol).join(", ") +
                ". Choose stocks marked Research."
              : "Add " +
                (allocation ? "at least two eligible holdings" : "a holding") +
                " in My Portfolio to start."}
          </p>
        ) : (
          <form
            className="grid grid-cols-1 gap-4"
            onSubmit={(e) => {
              e.preventDefault();
              run();
            }}
          >
            <fieldset
              disabled={busy}
              onChange={() => {
                show(undefined);
                compare(undefined);
                fail("");
              }}
              className="grid grid-cols-1 gap-4"
            >
              {allocation ? (
                <>
                  <p>
                    Fit minimum variance using 2019–24 returns, then compare three buy-and-hold
                    portfolios in 2025. Fees and taxes excluded.
                  </p>
                  <label>
                    Maximum stock weight (%){" "}
                    <input
                      className={control}
                      type="number"
                      value={cap}
                      min={Math.ceil(100 / ids.length)}
                      max={100}
                      required
                      onChange={(e) => limit(e.target.value)}
                    />
                  </label>
                </>
              ) : (
                <>
                  <p>
                    Hypothetical scenario · A direct price drop affects only the selected holding.
                    Production cuts use example supplier links with a 25% response assumption.
                  </p>
                  <div className={row}>
                    <select
                      className={control}
                      aria-label="Shock type"
                      value={mode}
                      onChange={(e) => select(e.target.value)}
                    >
                      <option value="price_drop">Price drop</option>
                      <option value="production_cut">Production cut</option>
                    </select>
                    <select
                      className={control}
                      aria-label="Source"
                      value={issuer?.id || ""}
                      onChange={(e) => set(e.target.value)}
                    >
                      {sources.map((s) => (
                        <option value={s.id} key={s.id}>
                          {s.symbol}
                        </option>
                      ))}
                    </select>
                    <label>
                      Shock (%){" "}
                      <input
                        type="number"
                        className={control + " w-24"}
                        step=".1"
                        min={0}
                        max={100}
                        required
                        value={shock}
                        onChange={(e) => change(e.target.value)}
                      />
                    </label>
                  </div>
                  {mc && (
                    <div className={row}>
                      <label>
                        Sessions{" "}
                        <input
                          className={control}
                          type="number"
                          min={1}
                          max={60}
                          required
                          value={days}
                          onChange={(e) => duration(e.target.value)}
                        />
                      </label>
                      <label>
                        Paths{" "}
                        <input
                          type="number"
                          className={control}
                          min={100}
                          max={3000}
                          required
                          value={paths}
                          onChange={(e) => runs(e.target.value)}
                        />
                      </label>
                    </div>
                  )}
                </>
              )}
              <div className={row}>
                <button className={primary} disabled={!allocation && !issuer}>
                  {busy ? "Calculating…" : allocation ? "Compare allocations" : "Run simulation"}
                </button>
                {allocation && (
                  <button className={secondary} type="button" onClick={(e) => {
                    if (e.currentTarget.form?.reportValidity()) void run(true);
                  }}>
                    Download PDF
                  </button>
                )}
              </div>
            </fieldset>
          </form>
        )}
        {(error || edges.error) && <p role="alert">{error || edges.error}</p>}
      </section>
      {result && (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <Metric
              icon={Activity}
              label="Starting value"
              value={money(result.initial)}
              detail="Entered amounts"
            />
            <Metric
              icon={Shield}
              label="Immediate loss"
              value={money(result.loss)}
              detail="Hypothetical"
            />
            <Metric
              icon={ChartLine}
              label="Remaining value"
              value={money(result.remaining)}
              detail="After shock"
            />
          </div>
          {result?.downside && page === "Analytics" && (
            <section className={panel}>
              <h2 className="text-xl font-semibold">Downside comparison</h2>
              <p>
                Each simulation uses the same sampled days with and without the shock. Losses are
                relative to initial capital.
              </p>
              {Object.entries(result.downside).map(([k, v]) => (
                <div key={k} className="border-t border-line pt-3">
                  <strong>{k === "baseline" ? "Without shock" : "With shock"}</strong>
                  <p>
                    Loss frequency {percent(v.loss_frequency)} · 95th percentile loss{" "}
                    {money(v.loss_p95_inr)} · Average loss in worst 5%{" "}
                    {money(v.worst_5_mean_loss_inr)} · Median maximum drawdown{" "}
                    {percent(v.median_max_drawdown)}
                  </p>
                </div>
              ))}
            </section>
          )}
          {path && (
            <section className={panel}>
              <Line
                points={path["50"].map((close, i) => ({ day: "Day " + i, close }))}
                label="Stressed median"
              />
              <p>
                Ending 5th–95th percentile · {money(path["5"].at(-1)!)} to{" "}
                {money(path["95"].at(-1)!)} · Baseline median{" "}
                {money(result.baseline_median!.at(-1)!)}
              </p>
              <p>
                Historical window 2019–25 · Seed 42 · Simulated outcomes can differ from future
                results.
              </p>
            </section>
          )}
          <section className={panel}>
            <h2 className="text-xl font-semibold">Immediate losses</h2>
            {Object.entries(result.loss_by_isin).map(([id, v]) => (
              <p key={id}>
                {symbol(id)} · {money(v)}
              </p>
            ))}
          </section>
        </>
      )}
      {analysis && (
        <section className={panel}>
          <h2 className="text-xl font-semibold">2025 outcomes</h2>
          {Object.entries(analysis.comparison).map(([k, r]) => (
            <div key={k}>
              <strong>{k.replace("_", " ")}</strong>
              <p>
                Return {percent(r.evaluation.total_return)} · Annual volatility{" "}
                {percent(r.evaluation.annual_volatility)} · Drawdown{" "}
                {percent(r.evaluation.max_drawdown)}
              </p>
              {r.evaluation.historical_var95 !== undefined && r.evaluation.historical_es95 !== undefined && <p className="text-sm text-muted">Historical daily 95% VaR {percent(r.evaluation.historical_var95)} · Expected shortfall {percent(r.evaluation.historical_es95)} · {r.evaluation.tail_observations} tail sessions</p>}
            </div>
          ))}
          <p>{analysis.note}</p>
          <button
            className={secondary}
            onClick={() =>
              exportCsv("weights", [
                ["ISIN", "Symbol", ...Object.keys(analysis.comparison)],
                ...ids.map((id) => [
                  id,
                  symbol(id),
                  ...Object.values(analysis.comparison).map((a) => a.weights[id]),
                ]),
              ])
            }
          >
            Export allocation weights
          </button>
        </section>
      )}
    </>
  );
}
