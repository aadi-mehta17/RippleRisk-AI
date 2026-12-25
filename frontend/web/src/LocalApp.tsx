import { useEffect, useMemo, useState } from "react";
import { Zap, RefreshCw } from "lucide-react";
import Workspace, { pageFromHash, pageHash, type Page } from "./Workspace";
import { StockExplorer, StockTable, type TableActions } from "./MarketDirectory";
import {
  RippleLoading,
  primary,
  secondary,
  control,
  pageTitle,
  eyebrowStyle,
  Badge,
} from "./dashboard-ui";
import { Details, Filings, Overview, Screen, panel, row, link } from "./Markets";
import { Network, Research, Workbench } from "./Research";
import {
  equity,
  money,
  request,
  sum,
  useData,
  type Portfolio,
  type List,
  type Snapshot,
  type Holdings,
  type Equity,
} from "./local";
import type { Stock } from "./contracts";

const titles: Partial<Record<Page, string>> = {
  Dashboard: "Market overview",
  Companies: "Stock Explorer",
  Network: "Company Network",
  Simulator: "Shock Simulator",
  Analytics: "Scenario Analytics",
  Reports: "Risk Reports",
  "AI Risk Predictor": "Underperformance research",
};
function example(stocks: Equity[]) {
  const amounts: Holdings = {
    TCS: 200000,
    ITC: 150000,
    RELIANCE: 300000,
    SBIN: 150000,
    MARUTI: 200000,
  };
  return Object.fromEntries(
    stocks
      .filter((s) => Object.hasOwn(amounts, s.nse) && s.simulation)
      .map((s) => [s.id, amounts[s.nse]]),
  );
}
type Account = {id:string; email:string};
export default function LocalApp() {
  const [account,setAccount] = useState<Account|null|undefined>(undefined);
  const [registration,setRegistration] = useState(false);
  const [email,setEmail] = useState("");
  const [password,setPassword] = useState("");
  const [failure,setFailure] = useState("");
  const [busy,setBusy] = useState(false);
  useEffect(()=>{
    request<Account>("auth/me").then(setAccount).catch(()=>setAccount(null));
  },[]);
  async function submit() {
    setBusy(true); setFailure("");
    try {
      setAccount(await request<Account>(registration?"auth/register":"auth/login",{email,password}));
      setPassword("");
    } catch(e){setFailure((e as Error).message)}
    finally {setBusy(false)}
  }
  async function logout(){
    await request("auth/logout",{});
    setAccount(null);
  }
  if(account===undefined)return <RippleLoading>Checking your session…</RippleLoading>;
  if(!account)return <main className="min-h-dvh grid lg:grid-cols-2 bg-page text-ink">
    <section className="bg-ocean text-white p-12 flex flex-col justify-center gap-5">
      <p className="text-aqua font-semibold">RippleRisk AI</p>
      <h1 className="text-4xl font-semibold">Understand the risks connecting your investments.</h1>
      <p>Indian equity research, portfolio simulations and company disclosures in your personal workspace.</p>
    </section>
    <section className="p-8 grid place-items-center">
      <form className="w-full max-w-sm grid gap-4" onSubmit={e=>{e.preventDefault();submit()}}>
        <h2 className={pageTitle}>{registration?"Create account":"Welcome back"}</h2>
        <label className="grid gap-1">Email <input className={control} autoComplete="email" type="email" required value={email} onChange={e=>setEmail(e.target.value)}/></label>
        <label className="grid gap-1">Password <input className={control} type="password" required minLength={12} maxLength={128} autoComplete={registration?"new-password":"current-password"} value={password} onChange={e=>setPassword(e.target.value)}/></label>
        {registration&&<p className="text-sm text-muted">Use at least 12 characters. Local accounts currently have no email verification or recovery.</p>}
        {failure&&<p role="alert" className="text-risk">{failure}</p>}
        <button className={primary} disabled={busy}>{busy?"Please wait…":registration?"Create account":"Sign in"}</button>
        <button type="button" className={secondary} disabled={busy} onClick={()=>{setRegistration(!registration);setFailure("")}}>{registration?"Already registered? Sign in":"Create an account"}</button>
      </form>
    </section>
  </main>;
  return <AccountWorkspace key={account.id} account={account} logout={logout}/>;
}

function AccountWorkspace({account,logout}:{account:Account;logout:()=>Promise<void>}) {
  const { data, error } = useData<Snapshot>("workspace");
  const portfolios = useData<Portfolio[]>("portfolios"),
    lists = useData<List[]>("watchlists");
  const issue = error || portfolios.error || lists.error;
  if (issue)
    return (
      <main className="m-8">
        <p role="alert">Unable to load the local workspace. {issue}</p>
        <button className={primary} onClick={() => location.reload()}>
          Retry
        </button>
      </main>
    );
  if (!data || !portfolios.data || !lists.data)
    return <RippleLoading>Opening the local exchange snapshot…</RippleLoading>;
  return <Connected data={data} initial={portfolios.data} saved={lists.data} account={account} logout={logout}/>;
}

function Connected({
  data,
  initial,
  saved,
  account,
  logout,
}: {
  data: Snapshot;
  initial: Portfolio[];
  saved: List[];
  account: Account;
  logout: ()=>Promise<void>;
}) {
  const stocks = useMemo(() => data.items.map((r) => equity(r)), [data]);
  const byId = useMemo(() => new Map(stocks.map((s) => [s.id, s])), [stocks]);
  const c = data.coverage;
  const [hash, route] = useState(location.hash),
    [dark, theme] = useState(localStorage.getItem("rr-theme") === "dark");
  const [profile, rename] = useState(account.email.split("@")[0]),
    [compare, setCompare] = useState<string[]>([]);
  const [portfolios, setPortfolios] = useState(initial),
    [lists, setLists] = useState(saved);
  const [portfolio, edit] = useState<Portfolio>(
    initial[0] ?? { id: "", name: "My portfolio", holdings: {} },
  );
  const [listId, chooseList] = useState(saved[0]?.id || ""),
    [listName, nameList] = useState("My watchlist");
  const [selected, select] = useState(""),
    [term, search] = useState(""),
    [amount, invest] = useState(10000);
  const [notice, notify] = useState(""),
    [busy, wait] = useState(false),
    [only, filter] = useState(false);
  const [prediction, pick] = useState("");
  const page = pageFromHash(hash),
    s = byId.get(hash.slice(7));
  const h = portfolio.holdings,
    ids = Object.keys(h),
    total = sum(Object.values(h));
  const list = lists.find((l) => l.id === listId),
    watch = list?.ids ?? [];
  const dirty =
    JSON.stringify(portfolio) !== JSON.stringify(portfolios.find((p) => p.id === portfolio.id)) &&
    (ids.length > 0 || !!portfolio.id);
  useEffect(() => {
    const change = () => {
      route(location.hash);
      notify("");
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    localStorage.setItem("rr-theme", dark ? "dark" : "light");
  }, [dark]);
  useEffect(() => {
    document.title = (titles[page] || page) + " · RippleRisk AI";
  }, [page]);
  function go(p: Page) {
    location.hash = pageHash(p);
  }
  function inspect(stock: Stock) {
    location.hash = "#stock/" + stock.id;
  }
  function add(id: string) {
    select(id);
    search(byId.get(id)?.symbol || "");
    invest(h[id] || 10000);
    filter(false);
    go("My Portfolio");
  }
  async function mutate(fn: () => Promise<void>) {
    if (busy) return;
    wait(true);
    notify("");
    try {
      await fn();
    } catch (e) {
      notify((e as Error).message);
    } finally {
      wait(false);
    }
  }
  function toggleWatch(id: string) {
    const next = watch.includes(id) ? watch.filter((x) => x !== id) : [...watch, id];
    if (!next.length && !confirm("Remove the final stock and delete this watchlist?")) return;
    mutate(async () => {
      if (!next.length && list) {
        await request("watchlists/" + list.id, undefined, "DELETE");
        setLists(lists.filter((l) => l.id !== list.id));
        chooseList("");
        notify("Watchlist removed.");
        return;
      }
      const saved = await request<List>(
        list ? "watchlists/" + list.id : "watchlists",
        { name: list?.name || listName, ids: next },
        list ? "PUT" : "POST",
      );
      setLists([saved, ...lists.filter((l) => l.id !== saved.id)]);
      chooseList(saved.id);
      notify("Updated " + saved.name);
    });
  }
  function holding(id: string, value: number) {
    const holdings = { ...h };
    if (value > 0) holdings[id] = value;
    else delete holdings[id];
    edit({ ...portfolio, holdings });
    notify("Draft changed. Save to keep it after reload.");
  }
  function swap(p: Portfolio) {
    if (!dirty || confirm("Discard unsaved portfolio edits?")) {
      edit(p);
      notify("");
      search("");
      select("");
    }
  }
  const actions: TableActions = {
    watch,
    toggleWatch,
    open: inspect,
    add,
    comparisonUniverse: stocks,
    setCompare,
  };
  const matches = useMemo(() => {
    const q = term.trim().toUpperCase();
    return stocks
      .filter(
        (s) =>
          (!only || s.simulation) &&
          [s.symbol, s.id, s.name, s.bse].some((v) => v?.toUpperCase().includes(q)),
      )
      .sort((a, b) => Number(b.symbol === q) - Number(a.symbol === q))
      .slice(0, 12);
  }, [stocks, term, only]);
  const choice = matches.find((s) => s.id === selected) ?? matches[0];
  const picked = watch.map((id) => byId.get(id)).filter((s): s is Equity => !!s);
  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => {
      event.preventDefault();
      event.returnValue = true;
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);
  const work = ["Simulator", "Analytics", "Monte Carlo", "Portfolio Analysis", "Reports"].includes(
    page,
  );
  const heading = page === "Stock Details" ? s?.name || "Stock unavailable" : titles[page] || page;
  const missing = ids.filter((id) => byId.get(id)?.price == null);
  const alerts = missing.length
    ? [
        {
          title: "Missing latest prices",
          type: "info" as const,
          area: "portfolio" as const,
          detail: missing.length + " holdings need a price check",
        },
      ]
    : [];
  const showSettings = [
    "Profile",
    "Settings",
    "Help",
    "Preferences",
    "Privacy",
    "About",
    "Glossary",
    "Disclaimer",
    "Notifications",
  ].includes(page);
  const watchSelect = (
    <select
      aria-label="Active watchlist"
      className={control}
      value={listId}
      onChange={(e) => chooseList(e.target.value)}
    >
      <option value="">New watchlist</option>
      {lists.map((l) => (
        <option key={l.id} value={l.id}>
          {l.name}
        </option>
      ))}
    </select>
  );
  return (
    <Workspace
      page={page}
      dark={dark}
      toggleTheme={() => theme(!dark)}
      updated={new Date(c.end)}
      unread={alerts.length}
      alerts={alerts}
      initials={
        profile
          .split(" ")
          .map((x) => x[0])
          .join("")
          .slice(0, 2)
          .toUpperCase() || "A"
      }
      profile={profile}
      openAssistant={() => go("Help")}
      go={go}
      stocks={stocks}
      inspect={inspect}
      openAlert={() => go("My Portfolio")}
    >
      <div className="flex justify-end gap-2 items-center px-6 pt-2 text-sm"><span className="text-muted">{account.email}</span><button className={secondary} onClick={()=>{if(!dirty||confirm("Sign out and discard unsaved edits?"))logout().catch(e=>notify(e.message))}}>Sign out</button></div>
      <main
        tabIndex={-1}
        id="workspace-content"
        className="mx-auto grid max-w-[1680px] grid-cols-1 gap-5 px-3 py-6 sm:px-6 xl:px-8"
      >
        <header className="flex flex-wrap items-end justify-between gap-4 pb-5 border-b border-line">
          <div className="min-w-0">
            <p className={eyebrowStyle}>Market intelligence / India</p>
            <h1 className={pageTitle + " my-2"}>{heading}</h1>
            <p className="text-muted">
              {page === "Dashboard"
                ? "Your holdings, market moves and the risks connecting them."
                : work
                  ? portfolio.name + " · " + money(total) + (dirty ? " · Unsaved draft" : "")
                  : "Local research workspace · Historical data"}
            </p>
          </div>
          {page === "Dashboard" && (
            <div className={row}>
              <button
                className={primary}
                onClick={() => go(ids.length ? "Simulator" : "My Portfolio")}
              >
                <Zap size={17} />
                {ids.length ? "Run a simulation" : "Set up portfolio"}
              </button>
              <button
                aria-label="Reload snapshot"
                className={secondary}
                onClick={() => {
                  location.reload();
                }}
              >
                <RefreshCw size={17} />
              </button>
            </div>
          )}
        </header>
        {notice && (
          <div role="status" className="rounded-lg bg-selected text-primary p-3">
            {notice}
          </div>
        )}
        {page === "Dashboard" && (
          <Overview
            stocks={stocks}
            c={c}
            h={h}
            inspect={inspect}
            open={(p) => (location.hash = p)}
          />
        )}
        {page === "Companies" && (
          <>
            <div className={row}>
              {watchSelect}
              <p>Latest raw closes · NSE preferred, then BSE. A dash means unavailable.</p>
            </div>
            <StockExplorer stocks={stocks} actions={actions} compare={compare} />
          </>
        )}
        {page === "Stock Details" &&
          (s ? (
            <Details
              key={s.id}
              s={s}
              actions={actions}
              add={() => add(s.id)}
              predict={() => {
                pick(s.id);
                go("AI Risk Predictor");
              }}
            />
          ) : (
            <button className={secondary} onClick={() => go("Companies")}>
              Return to Stock Explorer
            </button>
          ))}
        {(page === "Sector Heatmap" || page === "Stock Screener") && (
          <Screen
            stocks={stocks}
            actions={actions}
            compare={compare}
            heat={page === "Sector Heatmap"}
          />
        )}
        {page === "Market News" && <Filings />}
        {page === "Watchlists" && (
          <>
            <section className={panel}>
              <div className={row}>
                {watchSelect}
                {!list && (
                  <input
                    className={control}
                    aria-label="Watchlist name"
                    maxLength={80}
                    value={listName}
                    onChange={(e) => nameList(e.target.value)}
                  />
                )}
                <button className={primary} onClick={() => go("Companies")}>
                  Find stocks
                </button>
              </div>
              <p>
                Star a security in Stock Explorer to save it here. Removing the last security
                deletes the list after confirmation.
              </p>
            </section>
            {list && (
              <StockTable stocks={picked} actions={actions} label={list.name} compare={compare} />
            )}
          </>
        )}
        {page === "My Portfolio" && (
          <>
            <section className={panel}>
              <div className={row}>
                <select
                  className={control}
                  aria-label="Active portfolio"
                  value={portfolio.id}
                  onChange={(e) =>
                    swap(
                      portfolios.find((p) => p.id === e.target.value) ?? {
                        id: "",
                        holdings: {},
                        name: "My portfolio",
                      },
                    )
                  }
                >
                  <option value="">New portfolio</option>
                  {portfolios.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
                <input
                  className={control}
                  aria-label="Portfolio name"
                  maxLength={80}
                  value={portfolio.name}
                  onChange={(e) => edit({ ...portfolio, name: e.target.value })}
                />
                <button
                  disabled={busy || !ids.length || !portfolio.name.trim()}
                  className={primary}
                  onClick={() =>
                    mutate(async () => {
                      const saved = await request<Portfolio>(
                        "portfolios" + (portfolio.id ? "/" + portfolio.id : ""),
                        { holdings: h, name: portfolio.name },
                        portfolio.id ? "PUT" : "POST",
                      );
                      setPortfolios([saved, ...portfolios.filter((p) => p.id !== saved.id)]);
                      edit(saved);
                      notify("Saved locally.");
                    })
                  }
                >
                  Save portfolio
                </button>
                {portfolio.id && (
                  <button
                    className={secondary}
                    disabled={busy}
                    onClick={() => {
                      if (confirm("Delete this saved portfolio?"))
                        mutate(async () => {
                          await request("portfolios/" + portfolio.id, undefined, "DELETE");
                          setPortfolios(portfolios.filter((p) => p.id !== portfolio.id));
                          edit({ id: "", name: "My portfolio", holdings: {} });
                        });
                    }}
                  >
                    Delete
                  </button>
                )}
                <button
                  className={secondary}
                  onClick={() =>
                    swap({ id: "", name: "Five-stock example", holdings: example(stocks) })
                  }
                >
                  Load example
                </button>
              </div>
              <p>
                Enter current holding values in rupees. Research stocks support Monte Carlo and
                allocation tests. Drafts last until you reload.
              </p>
              <form
                className={row}
                onSubmit={(e) => {
                  e.preventDefault();
                  if (choice) {
                    holding(choice.id, amount);
                    select("");
                    search("");
                  }
                }}
              >
                <input
                  aria-label="Find holding"
                  className={control}
                  placeholder="Search symbol, ISIN or name"
                  value={term}
                  onChange={(e) => {
                    search(e.target.value);
                    select("");
                  }}
                />
                <select
                  aria-label="Security"
                  className={control + " w-56"}
                  value={choice?.id ?? ""}
                  onChange={(e) => select(e.target.value)}
                >
                  {matches.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.symbol} · {s.name}
                    </option>
                  ))}
                </select>
                <label>
                  INR{" "}
                  <input
                    className={control + " w-32"}
                    type="number"
                    min="0.01"
                    step=".01"
                    max="10000000000"
                    required
                    value={amount || ""}
                    onChange={(e) => invest(+e.target.value)}
                  />
                </label>
                <button
                  disabled={!choice || busy || (ids.length >= 100 && !h[choice.id])}
                  className={primary}
                >
                  {choice && h[choice.id] ? "Update holding" : "Add holding"}
                </button>
                <label>
                  <input
                    type="checkbox"
                    checked={only}
                    onChange={(e) => filter(e.target.checked)}
                  />{" "}
                  Research stocks only
                </label>
              </form>
              <h2 className="text-2xl font-semibold">
                {money(total)} · {ids.length} holdings{" "}
                {dirty && <Badge tone="amber">Unsaved</Badge>}
              </h2>
              {ids.map((id) => (
                <div className={row + " border-t border-line pt-2"} key={id}>
                  <button className={link} onClick={() => add(id)}>
                    {byId.get(id)?.symbol || id} · Edit
                  </button>
                  {!!byId.get(id)?.simulation && <Badge>Research</Badge>}
                  <strong className="ml-auto">{money(h[id])}</strong>
                  <button className={secondary} onClick={() => holding(id, 0)}>
                    Remove
                  </button>
                </div>
              ))}
              <div className={row}>
                <button className={primary} onClick={() => go("Simulator")}>
                  Run a simulation
                </button>
                <button className={secondary} onClick={() => go("Portfolio Analysis")}>
                  Compare weights
                </button>
              </div>
            </section>
          </>
        )}
        {work && (
          <Workbench key={page + JSON.stringify(h)} page={page} stocks={stocks} h={h} go={go} />
        )}
        {page === "Network" && <Network />}
        {(page === "AI Risk Predictor" || page === "Model Performance") && (
          <Research stocks={stocks} id={prediction} predict={page === "AI Risk Predictor"} />
        )}
        {(page === "Data Coverage" || page === "Data Sources") && (
          <section className={panel}>
            <h2 className="text-xl font-semibold">
              {c.directory} directory records · {c.active} active equities
            </h2>
            <p>
              {c.recent} stocks traded from {c.start} to {c.end}. {c.latest_session} traded in the
              last session. NSE and BSE closes are unadjusted.
            </p>
            <p>
              {stocks.filter((s) => s.simulation).length} stocks have adjusted research histories.
              The sample favours surviving companies.
            </p>
            <h3 className="font-semibold">Sector sources</h3>
            {Object.entries(c.by_source).map(([source, n]) => (
              <p key={source}>
                {source} · {n}
              </p>
            ))}
          </section>
        )}
        {showSettings && (
          <section className={panel}>
            <h2 className="text-xl font-semibold">Local workspace</h2>
            <div className={row}>
              <label>
                Display name{" "}
                <input
                  className={control}
                  value={profile}
                  maxLength={50}
                  onChange={(e) => rename(e.target.value)}
                />
              </label>
              <button className={secondary} onClick={() => theme(!dark)}>
                Switch to {dark ? "light" : "dark"} mode
              </button>
            </div>
            <p>
              Press Ctrl + K to find a stock or tool. Start in My Portfolio, enter current rupee
              amounts or load the five-stock example, then choose a simulation. Saving writes to the
              shared local database. The display name lasts for this session.
            </p>
            <p>
              Research results are historical. No automatic predictions trigger trades. Alerts flag
              missing data only. Holdings and watchlists are unencrypted on this computer.
            </p>
            {alerts.map((a) => (
              <p key={a.title}>{a.detail}</p>
            ))}
            <div className={row}>
              <button className={primary} onClick={() => go("My Portfolio")}>
                My Portfolio
              </button>
              <button className={secondary} onClick={() => go("Data Coverage")}>
                Data coverage
              </button>
              <a className={link} href="/docs" target="_blank" rel="noreferrer">
                API documentation ↗
              </a>
            </div>
          </section>
        )}
      </main>
    </Workspace>
  );
}
