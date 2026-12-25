"""Regime-aware, date-purged comparison against the frozen pooled model."""
import json
from hashlib import sha256

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .multi_sector import DATA, OUT, TARGET, design, explain, original, review_budget

FEATURES = {
    "tracking": ["tracking60"],
    "regime": ["tracking60", "market_volatility", "market_return", "dispersion", "tracking_rank"],
    "regime_relative": ["tracking60", "market_volatility", "market_return", "dispersion", "tracking_rank",
                        "relative20", "downside40", "drawdown60", "return_rank", "tracking_interaction"],
}
FEATURES["regime_nonlinear"] = [*FEATURES["regime_relative"], "log_tracking", "absolute_relative", "market_downside", "relative_rank_squared"]
FEATURES["regime_recent"] = FEATURES["regime_relative"].copy()


def feature_panel(prices):
    frame = design(prices)
    by_day = frame.groupby(level="date")
    frame["market_volatility"] = by_day.volatility20.transform("median")
    frame["market_return"] = by_day.return20.transform("mean")
    frame["dispersion"] = by_day.return20.transform("std")
    frame["tracking_rank"] = by_day.tracking60.rank(pct=True)
    frame["return_rank"] = by_day.relative20.rank(pct=True)
    frame["tracking_interaction"] = frame.tracking60 * frame.market_volatility
    frame["log_tracking"] = np.log1p(100 * frame.tracking60)
    frame["absolute_relative"] = frame.relative20.abs()
    frame["market_downside"] = frame.market_return.clip(upper=0)
    frame["relative_rank_squared"] = frame.return_rank.pow(2)
    return frame


def fit_model(train, name, cutoff):
    model = make_pipeline(StandardScaler(), LogisticRegression(C=.1, max_iter=300))
    options = {}
    if name == "regime_recent":
        # A fixed three-year half-life weights known recent outcomes more heavily.
        weights = np.exp2(-(cutoff - train.end).dt.days / (365.25 * 3))
        options = {"logisticregression__sample_weight": weights / weights.mean()}
    return model.fit(train[FEATURES[name]], train.excess.lt(-.05), **options)


def predictions(frame, year):
    start = pd.Timestamp(year, 1, 1)
    train = frame[frame.end < start]
    test = frame[(frame.index.get_level_values("date").year == year) & (frame.end.dt.year == year)]
    y = train.excess.lt(-.05)
    result = pd.DataFrame({"actual": test.excess.lt(-.05).astype(int), "constant": float(y.mean())}, index=test.index)
    for name, fields in FEATURES.items():
        model = fit_model(train, name, start)
        result[name] = model.predict_proba(test[fields])[:, 1]
    return result


def metrics(rows, name):
    actual, score = rows.actual, rows[name]
    bins = []
    for _, group in rows.assign(bin=pd.cut(score, np.linspace(0, 1, 11), include_lowest=True)).groupby("bin", observed=True):
        bins.append({"count": len(group), "predicted": float(group[name].mean()), "observed": float(group.actual.mean())})
    return {"brier": float(((actual-score)**2).mean()), "average_precision": float(average_precision_score(actual, score)),
            "calibration_error": sum(b["count"] * abs(b["predicted"]-b["observed"]) for b in bins)/len(rows),
            "calibration": bins}


def paired_interval(rows, candidate, baseline="tracking", length=40):
    gain = (((rows.actual-rows[baseline])**2)-((rows.actual-rows[candidate])**2)).groupby(level=0).mean().to_numpy()
    rng = np.random.default_rng(42)
    indices = (rng.integers(0, len(gain), size=(5000, (len(gain)+length-1)//length))[:, :, None]+np.arange(length)) % len(gain)
    samples = gain[indices.reshape(5000, -1)[:, :len(gain)]].mean(axis=1)
    return {"block_dates": length, "mean_gain": float(gain.mean()), "percentile_95": np.quantile(samples, [.025,.975]).tolist()}


def run():
    past = original()
    extension = pd.read_csv(DATA/"extension.csv", index_col=0, parse_dates=True)
    recent = extension.loc["2026", past.columns].drop(pd.Timestamp("2026-01-15"), errors="ignore")
    frame = pd.concat([feature_panel(past), feature_panel(recent)])
    methods = ["constant", *FEATURES]
    with threadpool_limits(limits=1):
        annual = {str(year): predictions(frame,year) for year in range(2021,2026)}
        validation = {name: float(np.mean([metrics(r,name)["brier"] for r in annual.values()])) for name in methods}
        selected = min(FEATURES,key=validation.get)
        test = predictions(frame,2026)
        train = frame[frame.end < pd.Timestamp(2026,1,1)]
        fields=FEATURES[selected]
        model=fit_model(train,selected,pd.Timestamp(2026,1,1))
        as_of=recent.index[-1]
        explanations=explain(model,frame.loc[as_of],fields)
    report = {"target": TARGET, "validation": validation, "selected": selected,
              "test": {name: metrics(test,name) for name in methods},
              "review_budgets": [review_budget(test,methods,fraction) for fraction in (.05,.10,.20)],
              "interval": paired_interval(test,selected), "test_rows": len(test), "dates": test.index.get_level_values(0).nunique(),
              "symbols": len(past.columns), "as_of":str(as_of.date()), "extension_sha256": sha256((DATA/"extension.csv").read_bytes()).hexdigest(),
              "status": "Exploratory comparison on previously reviewed 2026 outcomes; frozen model retained pending independent evaluation."}
    (OUT/"challenger.json").write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
    (OUT/"challenger_explanations.json").write_text(json.dumps(explanations,indent=2,allow_nan=False),encoding="utf-8")
    print(json.dumps({"selected": selected,"validation":validation,"test":{k:{n:v for n,v in m.items() if n!='calibration'} for k,m in report['test'].items()},"interval":report['interval']},indent=2))


if __name__ == "__main__":
    run()
