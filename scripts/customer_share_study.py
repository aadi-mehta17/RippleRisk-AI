"""Walk-forward test of incremental customer sales concentration."""
from compare_disruptions import EVENTS, PRICE, ROOT, event_rows
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

cases = [EVENTS[0], ("2021-04-20", EVENTS[1][1], {"ENDURANCE", "LUMAXIND"}),
         ("2021-08-31", "Maruti chip shortage", {"LUMAXIND"}),
         ("2022-12-06", "Maruti seat belt recall", {"LUMAXIND"}),
         ("2023-08-18", "Mahindra service action", {"LUMAXIND"})]
shares = {("2020-03-23", "ENDURANCE"): .389, ("2021-04-20", "LUMAXIND"): .10,
          ("2021-08-31", "LUMAXIND"): .36, ("2022-12-06", "LUMAXIND"): .32,
          ("2023-08-18", "LUMAXIND"): .14}
rows = event_rows(cases)
rows["reported_share"] = [shares.get((r.date, r.symbol)) for r in rows.itertuples()]
metrics = []
for date, name, _ in cases[2:]:
    train = rows[rows.end < date].copy()
    test = rows[rows.date == date].copy()
    for sample in [train, test]:
        # No numerical adjustment for unknown percentages or undocumented links.
        sample["share_deviation"] = (sample.reported_share - train.reported_share.mean()).fillna(0)
    for label, columns in {"prices": PRICE, "link": PRICE + ["linked"],
                           "share": PRICE + ["linked", "share_deviation"]}.items():
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
        model.fit(train[columns], train.outcome)
        p = model.predict_proba(test[columns])[:, 1]
        rows.loc[test.index, label] = p
        metrics.append((name, label, brier_score_loss(test.outcome, p), average_precision_score(test.outcome, p)))
scores = pd.DataFrame(metrics, columns=["event", "model", "brier", "average_precision"])
print(scores.to_string(index=False))
print(rows[rows.reported_share.notna()][["symbol","event","excess","link","share"]].to_string(index=False))
rows.to_csv(ROOT / "documentation/customer-share-predictions.csv", index=False)
scores.to_csv(ROOT / "documentation/customer-share-scores.csv", index=False)
