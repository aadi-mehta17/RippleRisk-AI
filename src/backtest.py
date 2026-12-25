"""Annual refits. Select by mean validation Brier score before scoring 2025."""
import hashlib
import json
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from .study_data import STUDY, ROOT, validate
from .preprocessing import FEATURES, features

CANDIDATES = ("constant", "logistic", "forest")


def split(data, year):
    start = pd.Timestamp(year, 1, 1)
    train = data[data.end < start]
    test = data[(data.index >= start) & (data.end.dt.year == year)]
    return train, test


def evaluate(data, year):
    train, test = split(data, year)
    y = train.excess < -0.05
    rows = test[["company", "end", "excess"]].copy()
    rows["actual"] = test.excess < -0.05
    rows["constant"] = y.mean()
    estimators = {
        "logistic": make_pipeline(StandardScaler(), LogisticRegression()),
        "forest": RandomForestClassifier(n_estimators=200, min_samples_leaf=30,
                                         random_state=42, n_jobs=2)
    }
    for name, model in estimators.items():
        model.fit(train[FEATURES], y)
        rows[name] = model.predict_proba(test[FEATURES])[:, 1]
    metrics = dict(train_rows=len(train), test_rows=len(test),
                   positives=int(rows.actual.sum()), prevalence=float(rows.actual.mean()))
    for name in CANDIDATES:
        score = rows[name]
        alert = score >= 0.5
        hits = int((rows.actual & alert).sum())
        metrics[name] = dict(
            brier=float(brier_score_loss(rows.actual, score)),
            average_precision=float(average_precision_score(rows.actual, score)),
            alerts=int(alert.sum()), hits=hits,
            precision=hits/int(alert.sum()) if alert.any() else None,
            recall=hits/metrics["positives"] if metrics["positives"] else None)
    return metrics, rows


def run():
    prices = pd.read_csv(STUDY, index_col="Date", parse_dates=True)
    validate(prices)
    data = features(prices).dropna()
    folds, predictions = {}, []
    for year in range(2021, 2025):
        metrics, rows = evaluate(data, year)
        folds[year] = metrics
        predictions.append(rows)
    means = {name: float(np.mean([fold[name]["brier"] for fold in folds.values()]))
             for name in CANDIDATES}
    selected = min(means, key=means.get)
    holdout, rows = evaluate(data, 2025)
    report = dict(dataset_sha256=hashlib.sha256(STUDY.read_bytes()).hexdigest(),
                  missing_benchmark=prices.index[prices.NIFTY_AUTO.isna()].strftime("%Y-%m-%d").tolist(),
                  validation=folds, mean_brier=means, selected=selected, holdout_2025=holdout)
    output = ROOT / "models"
    output.mkdir(exist_ok=True)
    pd.concat(predictions + [rows]).to_csv(output / "predictions.csv", index_label="Date")
    (output / "walk_forward.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print(means, selected, holdout)


if __name__ == "__main__":
    run()
