"""Build a self-contained public exhibit from the paired supplier experiment."""
import csv
from collections import defaultdict
from html import escape
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "frontend/web/public"
DATA = ROOT / "documentation/product-match-results.csv"
import sys
sys.path.insert(0, str(ROOT))
from src.supplier_evidence import LINKS


def render():
    with DATA.open(newline="") as source:
        rows = list(csv.DictReader(source))
    with (ROOT / "documentation/customer-share-predictions.csv").open(newline="") as source:
        training = list(csv.DictReader(source))
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        matured = [int(r["outcome"]) for r in training if r["end"] < row["date"]]
        row["prior_error"] = (mean(matured) - int(row["outcome"])) ** 2
        groups[row["kind"]][row["event"]].append(row)
    parts = ['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Supplier disruption study | RippleRisk</title><style>
    *{box-sizing:border-box}body{margin:auto;max-width:950px;padding:clamp(18px,4vw,48px);font:16px/1.55 system-ui;color:#182f33;background:#f7faf8}h1{font-size:clamp(30px,6vw,50px);line-height:1.08}h2{margin-top:2em}a{color:#006356}details{background:white;border:1px solid #bdcec9;border-radius:8px;padding:14px;margin:8px 0}summary{cursor:pointer;font-weight:650}table{border-collapse:collapse}th,td{border-bottom:1px solid #cbd6d3;text-align:left;padding:8px}small{color:#475d59}.scroll{overflow:auto}</style><main><a href="/">RippleRisk dashboard</a><h1>Do product links improve supplier forecasts?</h1><p>The target is a stock trailing NIFTY Auto by more than five percentage points over 20 trading sessions. Both models use prices and customer sales share. The second also records whether a disclosure ties a supplier to the affected vehicle or plant.</p><a href="supplier-study.csv" download>Download the supplier predictions (CSV)</a>''']
    for kind, events in sorted(groups.items()):
        parts.append(f'<h2>{ {"production":"Production cuts","recall":"Recalls"}[kind]}</h2>')
        def scores(field):
            return [mean(float(r[field]) for r in sample) for sample in events.values()]
        base, product = scores("baseline_brier"), scores("product_brier")
        gaps = [a-b for a,b in zip(base,product)]
        omitted = [mean(gaps[:i]+gaps[i+1:]) for i in range(len(gaps))]
        parts.append(f'<p>Mean Brier error across {len(events)} events: <b>{mean(base):.4f}</b> with sales share and <b>{mean(product):.4f}</b> with product evidence. Lower is better. Assigning every company the historical underperformance frequency from completed training events gives {mean(scores("prior_error")):.4f}.</p><p>Leaving out one event at a time puts the improvement between {min(omitted):+.4f} and {max(omitted):+.4f}. Positive values favour the product model.</p>')
        for event, sample in events.items():
            parts.append(f'<details><summary>{escape(event)} · {sample[0]["date"]}</summary><div class="scroll"><table><tr><th>Supplier</th><th>Customer share</th><th>Baseline risk</th><th>Product model risk</th><th>Return vs sector</th></tr>')
            for row in sample:
                vals = [row["symbol"], f'{float(row["reported_share"]):.1%}',f'{float(row["baseline"]):.2%}',f'{float(row["product"]):.2%}',f'{100*float(row["excess"]):+.2f} pp']
                parts.append('<tr>'+''.join(f'<td>{escape(v)}</td>' for v in vals)+'</tr>')
            parts.append('</table></div>')
            for row in sample:
                parts.append('<p>'+escape(row["symbol"]+' — '+(row["evidence"] or "Product or affected-plant link unverified."))+'</p>')
            parts.append(f'<a href="{LINKS[event][0]}">Event source</a>')
            if len(LINKS[event]) > 1:
                parts.append(f' · <a href="{LINKS[event][1]}">Supplier disclosure</a>')
            parts.append('</details>')
    graph_file = ROOT / "documentation/supplier-graph-errors.csv"
    with graph_file.open(newline="") as source:
        graph = list(csv.DictReader(source))
    parts.append('<h2>Does learning from the supplier graph help?</h2><p>A four-unit neural network receives the customer disruption through documented supplier links. The comparison network has identical settings and receives no edge messages. Both use the same completed training events. Lower average Brier error is better.</p><div class="scroll"><table><tr><th>Event type</th><th>Historical rate</th><th>Network without edges</th><th>Network with edges</th></tr>')
    for kind in sorted(groups):
        subset = [r for r in graph if r["kind"] == kind]
        values = [mean(float(r[k]) for r in subset) for k in ["historical_rate","no_edges","one_hop"]]
        parts.append(f"<tr><td>{kind.title()}</td>" + "".join(f"<td>{v:.4f}</td>" for v in values) + "</tr>")
    parts.append('</table></div><p>The historical rate had the lowest error in both groups. The graphs have one customer-to-supplier step. This experiment cannot measure longer supply chains.</p><a href="supplier-graph-forecasts.csv" download>Download graph model predictions</a>')
    graph_csv = ROOT / "documentation/supplier-graph-forecasts.csv"
    (PUBLIC / graph_csv.name).write_bytes(graph_csv.read_bytes())
    audit = ROOT / "documentation/supplier-window-audit.csv"
    with audit.open(newline="") as source:
        windows = defaultdict(dict)
        for record in csv.DictReader(source):
            windows[(record["date"], record["symbol"])][record["window"]] = record["outcome"]
    assert set(windows) == {(r["date"], r["symbol"]) for r in rows}
    changes = sum(w["announcement"] != w["next_close"] for w in windows.values())
    parts.append(f'<h2>Announcement timing</h2><p>Starting at the first trading close strictly after the announcement date and measuring the next 20 sessions changed {changes} of {len(windows)} underperformance labels. Both windows use the same saved predictions.</p><a href="supplier-window-audit.csv" download>Download both windows and benchmark errors</a>')
    (PUBLIC / audit.name).write_bytes(audit.read_bytes())
    parts.append('<h2>Interpretation</h2><p>Eight observations cover two suppliers and six events. Only two observations have verified product links. No source identifies either supplier as the manufacturer of the recalled part. At most one verified training observation was available per forecast. Estimated probabilities are exploratory.</p></main></html>')
    from confirmed_case_exhibit import render_confirmed
    parts[-1] = parts[-1].replace("</main></html>", "")
    parts.extend([render_confirmed(PUBLIC), "</main></html>"])
    (PUBLIC / "supplier-study.html").write_text("".join(parts), encoding="utf-8")
    (PUBLIC / "supplier-study.csv").write_bytes(DATA.read_bytes())


if __name__ == "__main__":
    render()
