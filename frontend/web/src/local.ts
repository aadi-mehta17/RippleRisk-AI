import { useEffect, useState } from "react";
import type { Stock, Exchange } from "./contracts";

export type Quote = {
  price: number;
  move: number | null;
  week: number | null;
  month: number | null;
  volume: number;
  trend: number[];
  raw_volatility60?: number | null;
  raw_drawdown60?: number | null;
};
export type RecordRow = {
  id: string;
  isin: string;
  company: string;
  nse: string;
  bse: string;
  bse_symbol: string;
  sector: string;
  industry: string;
  sector_source: string;
  sector_evidence?: string;
  simulation: number;
  exchanges: Exchange[];
  quotes: Partial<Record<Exchange, Quote>>;
  last_trade: string;
  price_days: number;
};
export type Equity = Stock & RecordRow & { trend: number[]; quoteVenue: Exchange | null };
export type Coverage = {
  directory: number;
  active: number;
  recent: number;
  latest_session: number;
  start: string;
  end: string;
  snapshot: string;
  by_source: Record<string, number>;
  sessions: Record<string, number>;
  venue_end: Record<string, string>;
};
export type Snapshot = { coverage: Coverage; items: RecordRow[]; revision?: string };
export type Holdings = Record<string, number>;
export type Portfolio = { name: string; id: string; holdings: Holdings };
export type List = { name: string; id: string; ids: string[] };
export type Filing = {
  venue: string;
  company: string;
  isin: string;
  date: string;
  event: string;
  tone: string;
  url: string;
  excerpt?: string;
  observed_change?: { from: string; to: string; return: number } | null;
};
export type Point = { day: string; close: number };
export const money = (n: number) =>
  n.toLocaleString("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
    minimumFractionDigits: 0,
  });
export const percent = (n: number | null) => (n == null ? "—" : (100 * n).toFixed(2) + "%");
export const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);
export function equity(r: RecordRow, venue?: Exchange): Equity {
  const exchange = venue ?? (r.quotes.NSE ? "NSE" : r.quotes.BSE ? "BSE" : undefined);
  const q = exchange ? r.quotes[exchange] : undefined;
  return {
    ...r,
    symbol: r.nse || r.bse_symbol || r.bse || r.id,
    name: r.company,
    bseCode: r.bse,
    status: "Active",
    price: q?.price ?? null,
    move: q?.move ?? null,
    volume: q?.volume ?? null,
    trend: q?.trend ?? [],
    quoteVenue: q ? exchange ?? null : null,
    capCr: null,
    risk: null,
    pe: null,
    pb: null,
    roe: null,
    debt: null,
    yield: null,
    revenueGrowth: null,
    profitGrowth: null,
    volatility: q?.raw_volatility60 ?? null,
    history: [],
  };
}
export async function request<T>(
  path: string,
  body?: object,
  method = body ? "POST" : "GET",
  signal?: AbortSignal,
): Promise<T> {
  const res = await fetch("/api/" + path, {
    cache: "no-store",
    method,
    signal,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw Error(
      typeof err.detail === "string"
        ? err.detail
        : err.detail?.[0]?.msg || "Request failed (" + res.status + ")",
    );
  }
  if (res.status === 204) return undefined as T;
  if (res.headers.get("content-type")?.includes("application/pdf")) return (await res.blob()) as T;
  return res.json();
}
export function useData<T>(path: string, post?: string) {
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const refresh = () => setRevision(value => value + 1);
    window.addEventListener('rr:market-updated', refresh);
    return () => window.removeEventListener('rr:market-updated', refresh);
  }, []);
  const key = path + (post ?? "");
  const [state, set] = useState<{ path: string; data?: T; error?: string }>({ path: "" });
  useEffect(() => {
    if (!path) return;
    const abort = new AbortController();
    request<T>(path, post ? JSON.parse(post) : undefined, post ? "POST" : "GET", abort.signal)
      .then((data) => {
        if (!abort.signal.aborted) set({ path: key, data });
      })
      .catch((e) => {
        if (!abort.signal.aborted) set({ path: key, error: e.message });
      });
    return () => abort.abort();
  }, [path, post, key, revision]);
  return state.path === key ? state : { path };
}
export function download(blob: Blob, name: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}
