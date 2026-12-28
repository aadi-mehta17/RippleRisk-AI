"""Sensitivity of fixed forecasts to an executable post-announcement window."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "documentation"


def evaluate():
    rows = pd.read_csv(DOC / "product-match-results.csv")
    training = pd.read_csv(DOC / "customer-share-predictions.csv")
    sector = pd.read_csv(ROOT / "data/study_prices.csv", index_col="Date").NIFTY_AUTO.dropna()
    panels = [pd.read_csv(ROOT / "data" / file, usecols=["Date", name], index_col="Date")
              for file, name in [("extended_prices.csv","ENDURANCE"),("expanded.csv","FIEMIND")]]
    prices = pd.concat(panels, axis=1).reindex(sector.index)
    results = []
    for row in rows.itertuples():
        matured = training.loc[training.end < row.date]
        assert len(matured) and not matured.duplicated(["date", "symbol"]).any()
        prior = matured.outcome.mean()
        dates = sector.index[sector.index > row.date][:21]
        assert len(dates) == 21
        start, end = dates[0], dates[-1]
        excess = prices.at[end,row.symbol]/prices.at[start,row.symbol] - sector.at[end]/sector.at[start]
        assert pd.notna(excess)
        for window, observed, entry, exit_day in [
                ("announcement",row.excess,sector.index[sector.index < row.date][-1],sector.index[sector.index >= row.date][19]),
                ("next_close",excess,start,end)]:
            outcome = int(observed < -.05)
            results.append(dict(event=row.event, date=row.date, symbol=row.symbol, kind=row.kind,
                window=window, entry=entry, exit=exit_day, excess=observed, outcome=outcome,
                training_rows=len(matured), historical_rate=prior,
                prior_error=(prior-outcome)**2, sales_error=(row.baseline-outcome)**2,
                product_error=(row.product-outcome)**2))
    results = pd.DataFrame(results)
    results.to_csv(DOC / "supplier-window-audit.csv",index=False)
    by_event = results.groupby(["window","kind","event"])[["prior_error","sales_error","product_error"]].mean()
    summary = by_event.groupby(["window","kind"]).mean()
    print(summary.round(4))
    pivot = results.pivot(index=["event","symbol"],columns="window",values="outcome")
    print("Changed labels:",pivot[pivot.announcement != pivot.next_close])
    return summary


if __name__ == "__main__":
    evaluate()
