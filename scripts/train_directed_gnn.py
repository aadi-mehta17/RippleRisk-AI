"""Offline expanding-window GNN ablation on the saved historical event panel."""
import sys
import json
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import brier_score_loss, average_precision_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.graph_learning import fit_graphs


def graph(frame, scaler, edges=True):
    price = scaler.transform(frame[["relative_return", "volatility"]])
    x = np.zeros((len(frame) + 1, 4), dtype=np.float32)
    x[1:, :2] = price
    x[:, 3] = float("recall" not in frame.event.iloc[0].lower() and "service" not in frame.event.iloc[0].lower())
    x[0, 2] = 1
    adjacency = np.zeros((len(x), len(x)), dtype=np.float32)
    if edges:
        adjacency[1:, 0] = frame.linked.to_numpy(dtype=float)
    return torch.tensor(x), torch.tensor(adjacency), torch.tensor(frame.outcome.to_numpy(dtype=np.float32))


def main():
    torch.set_num_threads(1)
    rows = pd.read_csv(ROOT / "documentation/customer-share-predictions.csv")
    results = []
    for day, test in rows.groupby("date", sort=True):
        train = rows[rows.end < day]
        if train.empty or train.outcome.nunique() < 2:
            continue
        scaler = StandardScaler().fit(train[["relative_return", "volatility"]])
        out = test[["date", "end", "event", "symbol", "outcome"]].copy()
        # Select graph influence only from a strictly earlier validation event.
        # With no usable inner split the graph contribution remains zero.
        alpha = 0.
        validation_day = train.date.max()
        inner = train[train.end < validation_day]
        validation = train[train.date == validation_day]
        if inner.event.nunique() >= 2 and inner.outcome.nunique() == 2:
            inner_scaler = StandardScaler().fit(inner[["relative_return", "volatility"]])
            validation_scores = {}
            for name, edges in [("no_edges", False), ("directed_gnn", True)]:
                graphs = [graph(g, inner_scaler, edges) for _, g in inner.groupby(["date", "event"])]
                scores = []
                for seed in (7, 19, 31):
                    model = fit_graphs(graphs, seed=seed)
                    x, adjacency, _ = graph(validation, inner_scaler, edges)
                    with torch.no_grad():
                        scores.append(torch.sigmoid(model(x, adjacency)[1:]).numpy())
                validation_scores[name] = np.mean(scores, axis=0)
            candidates = (0., .25, .5, 1.)
            alpha = min(candidates, key=lambda a: brier_score_loss(validation.outcome,
                (1-a)*validation_scores["no_edges"] + a*validation_scores["directed_gnn"]))
        out["graph_weight"] = alpha
        out["inner_validation_date"] = validation_day if len(inner) else ""
        for name, edges in [("no_edges", False), ("directed_gnn", True)]:
            graphs = [graph(group, scaler, edges) for _, group in train.groupby(["date", "event"])]
            predictions = []
            for seed in (7, 19, 31):
                model = fit_graphs(graphs, seed=seed)
                x, adjacency, _ = graph(test, scaler, edges)
                with torch.no_grad():
                    predictions.append(torch.sigmoid(model(x, adjacency)[1:]).numpy())
            out[name] = np.mean(predictions, axis=0)
        out["guarded_graph"] = (1-alpha)*out.no_edges + alpha*out.directed_gnn
        out["historical_rate"] = float(train.outcome.mean())
        results.append(out)
    output = pd.concat(results, ignore_index=True)
    output.to_csv(ROOT / "documentation/directed-gnn-predictions.csv", index=False)
    report = {"protocol": "Expanding window; only training labels ending before test event; 3 fixed seeds; train-only scaling; 150 epochs",
              "limitations": "Small retrospective panel. Recorded event links may have retrospective ascertainment bias. Not prospective validation or causal evidence.",
              "rows": len(output), "events": int(output.event.nunique()), "metrics": {}}
    report["guard_protocol"] = "Graph weight selected from 0, .25, .5, 1 using only the latest earlier completed event; inner fit must have at least two events. Otherwise use zero graph weight. This revised protocol uses previously reviewed data and needs future validation."
    for name in ("historical_rate", "no_edges", "directed_gnn", "guarded_graph"):
        report["metrics"][name] = {"brier": brier_score_loss(output.outcome, output[name]),
            "average_precision": average_precision_score(output.outcome, output[name])}
    report["event_metrics"] = [{"event": event, "rows": len(group), "graph_weight": float(group.graph_weight.iloc[0]),
        **{name: brier_score_loss(group.outcome, group[name]) for name in ("no_edges", "directed_gnn", "guarded_graph")}}
        for event, group in output.groupby("event")]
    (ROOT / "documentation/directed-gnn-evaluation.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
