"""Rebuild the Hero shutdown case using the checked-in daily price panels."""
from pathlib import Path
import pandas as pd

root = Path(__file__).resolve().parents[1]
sector = pd.read_csv(root / "data/study_prices.csv", index_col="Date")["NIFTY_AUTO"].dropna()
suppliers = pd.read_csv(root / "data/extended_prices.csv", index_col="Date")
# Choose a peer before inspecting event outcomes: nearest prior 60-session
# daily-return correlation among the other firms in the extended panel.
prior = suppliers.reindex(sector.loc[:"2021-04-19"].tail(61).index)
returns = prior.pct_change(fill_method=None).dropna(axis=1, thresh=60)
correlations = returns.corr(min_periods=60)["ENDURANCE"].drop("ENDURANCE")
peer = correlations.idxmax()
window = sector.loc["2021-04-20":].head(20)
dates = [prior.index[-1], window.index[-1]]
panel = suppliers[["ENDURANCE", peer]].join(sector).loc[dates]
assert len(window) == 20 and panel.notna().all().all()
result = 100 * (panel.iloc[1] / panel.iloc[0] - 1)
out = pd.DataFrame({"return_pct": result, "excess_pp": result - result["NIFTY_AUTO"]})
print(dates, peer, round(correlations[peer], 3))
print(out.round(3))
out.rename_axis("symbol").round(6).to_csv(root / "documentation/hero-2021-outcomes.csv")
