import json
import pickle
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score, precision_score, recall_score, brier_score_loss
from .data_collection import PRICES, ROOT
from .knowledge_graph import build_graph
from .preprocessing import features, FEATURES


def train():
    graph = build_graph()
    print(graph)
    data = features(pd.read_csv(PRICES, index_col="Date", parse_dates=True)).dropna()
    train = data[data.end < "2024-01-01"]
    test = data[data.index >= "2024-01-01"]
    y = train.excess < -0.05
    actual = test.excess < -0.05
    model = RandomForestClassifier(n_estimators=200, min_samples_leaf=30,
                                   random_state=42, n_jobs=2)
    model.fit(train[FEATURES], y)
    prob = model.predict_proba(test[FEATURES])[:, 1]
    predicted = prob >= 0.5
    scores = dict(train_rows=len(train), test_rows=len(test),
                  prevalence=float(actual.mean()), average_precision=average_precision_score(actual, prob),
                  precision=precision_score(actual, predicted, zero_division=0),
                  recall=recall_score(actual, predicted, zero_division=0),
                  alerts=int(predicted.sum()), brier=brier_score_loss(actual, prob),
                  constant_brier=float(((actual.astype(float)-y.mean())**2).mean()))
    output = ROOT / "models"
    output.mkdir(exist_ok=True)
    (output / "random_forest.pkl").write_bytes(pickle.dumps(model))
    (output / "evaluation.json").write_text(json.dumps(scores, indent=2))
    print(scores)


if __name__ == "__main__":
    train()
