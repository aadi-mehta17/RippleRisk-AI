"""Paired event study with a dated, documented product or affected-plant link."""
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from compare_disruptions import ROOT, PRICE, event_rows

dest = ROOT / "documentation"
train_panel = pd.read_csv(dest / "customer-share-predictions.csv")
test_panel = pd.read_csv(dest / "non-lumax-event-results.csv")
suzuki = event_rows([("2024-07-25", "Suzuki Access recall", {"FIEMIND"})], ("FIEMIND",))
suzuki = suzuki[suzuki.symbol == "FIEMIND"].assign(kind="recall", reported_share=.0772)
test_panel = pd.concat([test_panel, suzuki], ignore_index=True)
# A one indicates documentary evidence. Zero denotes no qualifying evidence recorded.
# Restrict training matches to an actual product or component tied to the affected site.
verified = {("2021-04-20", "ENDURANCE"): "Hero Halol fork and shock supply; all plants paused",
            ("2024-07-25", "FIEMIND"): "Access tail lamp, winkers and mirrors; recalled cord unverified",
            ("2025-08-06", "ENDURANCE"): "Management linked Bajaj business to Chetak volumes. Specific parts and magnet supplier unverified."}
for panel in (train_panel, test_panel):
    panel["evidence"] = [verified.get((r.date,r.symbol), "") for r in panel.itertuples()]
    panel["documented_match"] = panel.evidence.ne("").astype(int)
out = []
for date, test in test_panel.groupby("date"):
    test = test.copy()
    train = train_panel[train_panel.end < date].copy()
    for frame in (train,test):
        frame["share_deviation"] = (frame.reported_share - train.reported_share.mean()).fillna(0)
    baseline = PRICE + ["linked","share_deviation"]
    for name, cols in [("baseline",baseline),("product",baseline+["documented_match"])]:
        fit = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
        fit.fit(train[cols],train.outcome)
        test[name] = fit.predict_proba(test[cols])[:,1]
        test[name+"_brier"] = (test[name]-test.outcome)**2
    test["train_matches"] = train.documented_match.sum()
    out.append(test)
rows = pd.concat(out)
assert (rows.share.dropna() - rows.loc[rows.share.notna(),"baseline"]).abs().max()<1e-8
fields=["date","symbol","event","kind","reported_share","documented_match","evidence","train_matches","excess","outcome","baseline","product","baseline_brier","product_brier"]
rows[fields].to_csv(dest/"product-match-results.csv",index=False)
event_scores = rows.groupby(["kind","event"])[["baseline_brier","product_brier"]].mean()
print(event_scores)
print(event_scores.groupby("kind").mean())
print(rows.loc[rows.documented_match.eq(1),["symbol","event","baseline","product","excess"]])
