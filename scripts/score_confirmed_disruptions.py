"""Score post-filing returns, using benchmark sessions without forward filling."""
import json
from pathlib import Path
import pandas as pd
import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "data/confirmed_disruptions.json").read_text())
CACHE = ROOT / ".local/confirmed-disruptions"
DOC = ROOT / "documentation"


def read_series(case, ticker):
    path = CACHE / f"{case}-{ticker}.json"
    return pd.Series(json.loads(path.read_text()),dtype=float).sort_index()


def run():
    records, edges = [], []
    for case in CASES:
        key, chain = case["id"],case["chain"]
        graph = nx.DiGraph()
        for supplier, customer in zip(chain, chain[1:]):
            graph.add_edge(supplier,customer)
            edges.append({"case":key,"supplier":supplier,"customer":customer,"source":case.get("path_source",case["url"]),
                          "identity_known":not supplier.startswith("Unidentified")})
        assert nx.shortest_path(graph,chain[0],chain[-1]) == chain
        benchmark = read_series(key,case["benchmark"])
        days = benchmark[benchmark.index > case["date"]].index[:21]
        assert len(days)==21
        for symbol,role in case["securities"].items():
            panel=read_series(key,symbol).reindex(days)
            available=panel.notna().all()
            r=panel.iloc[-1]/panel.iloc[0]-1 if available else float("nan")
            b=benchmark[days[-1]]/benchmark[days[0]]-1
            records.append({"case":key,"kind":case["kind"],"symbol":symbol,"role":role,
                "anchor":case["date"],"start":days[0],"end":days[-1],"benchmark":case["benchmark"],
                "start_adjusted":panel.iloc[0],"end_adjusted":panel.iloc[-1],"benchmark_start":benchmark[days[0]],
                "benchmark_end":benchmark[days[-1]],"return":r,"benchmark_return":b,"excess_pp":100*(r-b),
                "underperformed":int(r-b<-.05) if available else None,"source":case["url"]})
    result=pd.DataFrame(records)
    result.to_csv(DOC/"confirmed-case-outcomes.csv",index=False)
    pd.DataFrame(edges).to_csv(DOC/"confirmed-case-edges.csv",index=False)
    print(result[["case","symbol","start","end","excess_pp"]].round(2).to_string(index=False))

if __name__ == "__main__":
    run()
