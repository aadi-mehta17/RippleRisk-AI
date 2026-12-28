"""External supplier test. Fit only on matured rows of the earlier experiment."""
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from compare_disruptions import ROOT, PRICE, event_rows

# Event-date anchor, kind, supplier and customer fraction on issuer-reported basis.
events = [
    ("2021-05-12", "Royal Enfield shutdown", "production", {"ENDURANCE": .068, "FIEMIND": .0352}),
    ("2024-02-15", "Yamaha brake recall", "recall", {"FIEMIND": .1857}),
    ("2024-09-28", "Royal Enfield reflector recall", "recall", {"ENDURANCE": .051, "FIEMIND": .0343}),
    ("2025-04-16", "Hero supply pause", "production", {"ENDURANCE": .035}),
    ("2025-08-06", "Bajaj magnet shortage update", "production", {"ENDURANCE": .380}),
]
prior = pd.read_csv(ROOT / "documentation/customer-share-predictions.csv")
cases = [(date, name, set(shares)) for date, name, _, shares in events]
panel = event_rows(cases, extra_symbols=("FIEMIND",))
outputs = []
for date, name, kind, shares in events:
    train = prior[prior.end < date].copy()
    test = panel[(panel.date == date) & panel.symbol.isin(shares)].copy()
    assert len(test) == len(shares)
    test["kind"] = kind
    test["reported_share"] = test.symbol.map(shares)
    for sample in [train, test]:
        sample["share_deviation"] = (sample.reported_share - train.reported_share.mean()).fillna(0)
    for label, features in {"price": PRICE, "link": PRICE + ["linked"],
                      "share": PRICE + ["linked", "share_deviation"]}.items():
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
        model.fit(train[features], train.outcome)
        test[label] = model.predict_proba(test[features])[:, 1]
        test[label + "_error"] = (test[label] - test.outcome) ** 2
    outputs.append(test)
rows = pd.concat(outputs)
rows.to_csv(ROOT / "documentation/non-lumax-event-results.csv", index=False)
errors = ["price_error", "link_error", "share_error"]
per_event = rows.groupby(["kind", "event"])[errors].mean()
print(per_event.round(4))
print(per_event.groupby("kind").mean().round(4))
print(rows[["event", "symbol", "outcome","excess","link","share"]].to_string(index=False))
