"""Walk-forward comparison of a small directed graph convolution and matched MLP."""
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "documentation"
KIND = {
    "Bajaj pandemic closure": "production", "Hero pandemic closure": "production",
    "Maruti chip shortage": "production", "Maruti seat belt recall": "recall",
    "Mahindra service action": "recall",
}
from compare_disruptions import event_rows, PRICE


def messages(frame):
    # Index 0 is the disrupted customer. Other nodes represent candidate suppliers.
    # An incoming edge carries the customer's shock and disruption type.
    adjacency = np.zeros((len(frame)+1, len(frame)+1))
    adjacency[1:, 0] = frame.linked
    source = np.zeros((len(frame)+1, 2))
    source[0] = [1, float(frame.kind.iloc[0] == "production")]
    return (adjacency @ source)[1:]


def features(rows, graph):
    parts = []
    for _, event in rows.groupby("date", sort=False):
        x = event[PRICE].copy()
        # Both models observe the same event category and pre-event price history.
        x["production"] = float(event.kind.iloc[0] == "production")
        signal = messages(event) if graph else np.zeros((len(event), 2))
        x[["customer_shock","production_shock"]] = signal
        parts.append(x)
    return pd.concat(parts).loc[rows.index]


def run():
    train_data = pd.read_csv(DOC / "customer-share-predictions.csv")
    train_data["kind"] = train_data.event.map(KIND)
    assert train_data.kind.notna().all()
    sample = pd.read_csv(DOC / "product-match-results.csv")
    cases = [(date, group.event.iloc[0], set(group.symbol)) for date, group in sample.groupby("date")]
    external = event_rows(cases, ("FIEMIND",))
    external = external.merge(sample[["date","symbol","kind","outcome"]], on=["date","symbol"], suffixes=("", "_saved"), validate="one_to_one")
    assert len(external) == len(sample) and external.outcome.equals(external.outcome_saved)
    outputs = []
    for date, test in external.groupby("date"):
        train = train_data.loc[train_data.end < date]
        test = test.copy()
        test["historical_rate"] = train.outcome.mean()
        for key, graph in [("no_edges",False),("one_hop",True)]:
            # Single tanh graph-convolution layer, four hidden units, logistic output.
            # Fit a fixed seed ensemble to reduce dependence on one initialization.
            predictions = []
            for seed in (7, 19, 31):
                model = make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(4,),
                    activation="tanh",solver="lbfgs",alpha=1,max_iter=1000,random_state=seed))
                with warnings.catch_warnings():
                    warnings.simplefilter("error",ConvergenceWarning)
                    model.fit(features(train,graph), train.outcome)
                predictions.append(model.predict_proba(features(test,graph))[:,1])
            test[key] = np.mean(predictions, axis=0)
        outputs.append(test)
    rows = pd.concat(outputs)
    scores = ["historical_rate","no_edges","one_hop"]
    error = rows[scores].sub(rows.outcome, axis=0).pow(2)
    event_means = error.groupby([rows.kind, rows.event]).mean()
    print(event_means.groupby(level=0).mean().round(4))
    rows[["date","event","kind","symbol","outcome",*scores]].to_csv(DOC / "supplier-graph-forecasts.csv",index=False)
    event_means.to_csv(DOC / "supplier-graph-errors.csv")


if __name__ == "__main__":
    run()
