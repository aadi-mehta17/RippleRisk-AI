"""Render the confirmed-case section and linked datasets for the local dashboard."""
import csv
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT/"documentation"


def render_confirmed(public):
    cases = json.loads((ROOT/"data/confirmed_disruptions.json").read_text())
    with (DOC/"confirmed-case-outcomes.csv").open() as source:
        rows=list(csv.DictReader(source))
    parts = ['<h2>Confirmed component cases</h2><p>Six disruptions with source-linked supply chains. Returns run from the first benchmark close after disclosure through 20 more sessions. US shares use SPY; the other cases use local industry benchmarks.</p>']
    for c in cases:
        parts.append(f'<details><summary>{escape(c["date"])} · {escape(" → ".join(c["chain"]))}</summary><p>{escape(c["part"])}</p>')
        for r in rows:
            if r["case"]==c["id"]:
                parts.append(f'<p>{escape(r["symbol"])} · {escape(r["role"])} · {float(r["excess_pp"]):+.2f} percentage points against {escape(r["benchmark"])}</p>')
        for label,url in [("Event source",c["url"]),("Supply chain research",c.get("path_source"))]:
            if url: parts.append(f'<a href="{escape(url)}">{label}</a> ')
        parts.append('</details>')
    parts.append('<p>Across seven priced downstream observations on fully named paths, extending alerts beyond one tier added four warnings. Only Autoliv crossed the underperformance threshold. These paths were reconstructed retrospectively.</p><p>The local language model missed all four supported claims on four new filings. A dedicated form reader recovered both manufacturer fields on two additional filings.</p>')
    for name,label in [("confirmed-case-outcomes.csv","Market outcomes"),("confirmed-case-edges.csv","Documented relationships"),("confirmed-path-warnings.csv","One-hop and multi-hop warnings"),("new-filing-extraction.json","Extraction evaluation"),("recall-field-validation.json","Manufacturer field checks")]:
        (public/name).write_bytes((DOC/name).read_bytes())
        parts.append(f'<p><a href="{name}" download>{label}</a></p>')
    return "".join(parts)
