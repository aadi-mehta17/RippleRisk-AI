"""Compare two expanding-window logistic models on dated auto disruptions."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
# One row per event episode. Group March 2020 closures to avoid duplicate outcomes.
EVENTS = [
    ("2020-03-23", "Bajaj pandemic closure", {"ENDURANCE"}),
    ("2021-04-20", "Hero pandemic closure", {"ENDURANCE"}),
    ("2025-04-16", "Hero supply alignment", {"ENDURANCE", "LUMAXIND"}),
]
PRICE = ["relative_return", "volatility"]


def event_rows(events=EVENTS, extra_symbols=()):
    sector = pd.read_csv(ROOT / "data/study_prices.csv", index_col="Date").NIFTY_AUTO.dropna()
    prices = pd.read_csv(ROOT / "data/extended_prices.csv", index_col="Date").reindex(sector.index)
    if extra_symbols:
        extra = pd.read_csv(ROOT / "data/expanded.csv", index_col="Date", usecols=["Date", *extra_symbols])
        prices = prices.join(extra)
    cases = []
    for date, name, links in events:
        before = prices.loc[prices.index < date].tail(21)
        after = sector.loc[date:].head(20)
        assert len(after) == 20 and len(before) == 21
        prior_index = sector.loc[before.index]
        excess = prices.loc[after.index[-1]] / before.iloc[-1] - after.iloc[-1] / prior_index.iloc[-1]
        frame = pd.DataFrame({
            "relative_return": before.iloc[-1] / before.iloc[0] - prior_index.iloc[-1] / prior_index.iloc[0],
            "volatility": before.pct_change(fill_method=None).iloc[1:].std(),
            "linked": prices.columns.isin(links).astype(int),
            "excess": excess,
        }).loc[before.notna().all()].dropna()
        assert links.issubset(frame.index)
        cases.append(frame.assign(event=name, date=date, end=after.index[-1], outcome=(frame.excess < -0.05).astype(int)))
    return pd.concat(cases).rename_axis("symbol").reset_index()


def evaluate():
    rows = event_rows()
    for date, name, _ in EVENTS[1:]:
        train = rows[rows.end < date]
        mask = rows.date == date
        test = rows[mask]
        for prediction, features in [("price", PRICE), ("price_link", PRICE + ["linked"])]:
            model = make_pipeline(StandardScaler(), LogisticRegression(C=1, max_iter=1000))
            model.fit(train[features], train.outcome)
            scores = model.predict_proba(test[features])[:, 1]
            rows.loc[mask, prediction] = scores
            print(name, prediction, len(test), int(test.outcome.sum()),
                  "Brier", round(brier_score_loss(test.outcome, scores), 4),
                  "AP", round(average_precision_score(test.outcome, scores), 4))
    print(rows.loc[rows.linked == 1, ["event", "symbol", "excess", "price", "price_link"]].to_string(index=False))
    rows.to_csv(ROOT / "documentation/disruption-comparison.csv", index=False)


if __name__ == "__main__":
    evaluate()
