import pandas as pd
from .data_collection import SYMBOLS

FEATURES = ["return5", "return20", "vol20", "relative20", "corr60"]


def features(prices):
    if not prices.index.is_monotonic_increasing or not prices.index.is_unique:
        raise ValueError("Expected unique dates in ascending order")
    if (prices <= 0).any().any():
        raise ValueError("Invalid close")
    daily = prices.pct_change(fill_method=None)
    monthly = prices.pct_change(20, fill_method=None)
    ahead = monthly.shift(-20)
    rows = []
    for name in SYMBOLS:
        rows.append(pd.DataFrame(dict(
            company=name, return5=prices[name].pct_change(5, fill_method=None),
            return20=monthly[name], vol20=daily[name].rolling(20).std(),
            relative20=monthly[name]-monthly.NIFTY_AUTO,
            corr60=daily[name].rolling(60, min_periods=50).corr(daily.NIFTY_AUTO),
            end=prices.index.to_series().shift(-20),
            excess=ahead[name]-ahead.NIFTY_AUTO)))
    return pd.concat(rows).sort_index().dropna(subset=FEATURES)
