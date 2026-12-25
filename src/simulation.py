"""Long-only, buy-and-hold portfolio scenarios with a joint block bootstrap."""
import numpy as np
import pandas as pd
from ripple import exposure


def scenario(graph, source, cut, sensitivity):
    if source not in graph or not 0 <= sensitivity <= 1:
        raise ValueError("Invalid source or sensitivity")
    edges = {u: {v: d["share"] for v, d in graph[u].items()} for u in graph}
    routes = exposure(edges, source, cut)
    scores = pd.Series({n: routes.get(n, (0, ()))[0] for n in graph}, dtype=float)
    return pd.DataFrame({"Exposure": scores, "Haircut": scores * sensitivity,
                         "Route": [" → ".join(routes[n][1]) if n in routes else "—"
                                   for n in scores.index]})


def simulate(prices, holdings, haircuts, days=20, paths=3000, seed=42):
    if not prices.columns.is_unique or not prices.index.is_unique or not prices.index.is_monotonic_increasing:
        raise ValueError("Expected unique stocks and ordered dates")
    for series in (holdings, haircuts):
        if not series.index.is_unique or not prices.columns.isin(series.index).all():
            raise ValueError("Missing or duplicate stock identifier")
    if (holdings.loc[~holdings.index.isin(prices.columns)] != 0).any():
        raise ValueError("Holding has no matching price series")
    amounts = holdings.reindex(prices.columns).to_numpy(dtype=float)
    hits = haircuts.reindex(prices.columns).to_numpy(dtype=float)
    if (not np.isfinite(amounts).all() or (amounts < 0).any() or amounts.sum() <= 0
            or not np.isfinite(hits).all() or (hits < 0).any() or (hits > 1).any()):
        raise ValueError("Enter positive total holdings and valid haircuts")
    if not 1 <= days <= 60 or not 1 <= paths <= 10000 or len(prices) < 6:
        raise ValueError("Invalid simulation size or price history")
    if not np.isfinite(prices).all().all() or (prices <= 0).any().any():
        raise ValueError("Invalid stock price")
    gross = 1 + prices.pct_change(fill_method=None).iloc[1:].to_numpy()
    # Every stock uses the same sampled dates, preserving cross-stock dependence.
    starts = np.random.default_rng(seed).integers(0, len(gross)-4, (paths, (days+4)//5))
    idx = (starts[:, :, None] + np.arange(5)).reshape(paths, -1)[:, :days]
    base = np.empty((paths, days+1))
    stressed = np.empty_like(base)
    value = np.broadcast_to(amounts, (paths, len(amounts))).copy()
    for t in range(days+1):
        if t:
            value *= gross[idx[:, t-1]]
        base[:, t] = value.sum(axis=1)
        stressed[:, t] = value @ (1-hits)
    return base, stressed


def downside(paths, initial):
    """Equal-weight empirical losses from original capital, including day-zero shock."""
    if initial <= 0 or not np.isfinite(initial) or paths.ndim != 2 or not paths.size:
        raise ValueError("Invalid capital or simulation")
    if not np.isfinite(paths).all() or (paths<0).any():
        raise ValueError("Invalid path value")
    losses = np.sort(initial - paths[:, -1])[::-1]
    # Fractional weighting keeps the tail exactly 5% even with ties or odd path counts.
    mass = len(losses)/20
    whole = int(mass)
    tail = (losses[:whole].sum() + losses[whole]*(mass-whole))/mass
    peaks = np.maximum(initial, np.maximum.accumulate(paths, axis=1))
    drawdowns = (1-paths/peaks).max(axis=1)
    return dict(loss_frequency=float(np.mean(losses>0)),
                loss_p95_inr=round(float(np.quantile(losses,.95,method="inverted_cdf")),2),
                worst_5_mean_loss_inr=round(float(tail),2),
                median_max_drawdown=float(np.median(drawdowns)))


def compare_paths(base, stress):
    initial=float(base[0,0])
    return {"baseline":downside(base,initial),"stressed":downside(stress,initial)}
