"""Historical disclosures are intentionally independent of scenario assumptions."""
import csv
import json
from collections import defaultdict
from .data_collection import ROOT

DATA = ROOT / "data"


def disclosed_links():
    sources = json.loads((DATA/"disclosures.json").read_text())
    totals = defaultdict(float)
    seen = set()
    links = []
    with (DATA/"disclosed_links.csv").open(encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            c,s,p = row["customer"],row["supplier"],row["period"]
            if not c or c==s or (c,s,p) in seen:
                raise ValueError("Invalid or duplicate disclosure")
            seen.add((c,s,p))
            page = int(row["page"])
            if page<1 or not sources[s].startswith("https://"):
                raise ValueError("Missing source")
            share = float(row["share"]) if row["share"] else None
            if share is not None:
                totals[s,p] += share
                if not 0 < share <= 1 or totals[s,p] > 1:
                    raise ValueError("Invalid revenue share")
            links.append({**row,"segment":"Automotive","status":"disclosed","share":share,"page":page,
                          "url":f"{sources[s]}#page={page}"})
    for event in json.loads((DATA/"contract_links.json").read_text()):
        key = event["customer"], event["supplier"], event["period"]
        if key in seen or key[0]==key[1] or not event["url"].startswith("https://"):
            raise ValueError("Invalid contract evidence")
        seen.add(key)
        links.append({"page":None, **event, "share":None, "status":"disclosed"})
    return links


def neighborhood(symbol=None, depth=1, segment=None):
    rows = [r for r in disclosed_links() if not segment or r["segment"]==segment]
    if symbol is None:
        return rows
    symbols = {r[k] for r in rows for k in ("customer","supplier")}
    if symbol not in symbols:
        return []
    direct = {(r["supplier"],r["segment"]) for r in rows if r["customer"]==symbol}
    return [r for r in rows if symbol in (r["customer"],r["supplier"]) or
            (depth==2 and (r["customer"],r["segment"]) in direct)]


def trace_portfolio(source, holdings, depth=2, segment=None):
    """Trace historical customer-to-supplier paths. No revenue or price weighting."""
    from math import isfinite
    links = neighborhood(segment=segment)
    universe = {r[k] for r in links for k in ("customer","supplier")}
    if source not in universe or depth not in (1,2):
        raise ValueError("Choose a mapped source and one or two supplier levels")
    if not holdings or any(not isfinite(v) or v <= 0 for v in holdings.values()):
        raise ValueError("Positive holding values required")
    paths = defaultdict(list)

    def visit(node, route):
        if len(route) == depth:
            return
        for link in links:
            if route and route[-1]["segment"]!=link["segment"]:
                continue
            dest = link["supplier"]
            if link["customer"] != node or dest == source or any(e["supplier"] == dest for e in route):
                continue
            path = route + [link]
            paths[dest].append(path)
            visit(dest, path)

    visit(source, [])
    items = []
    for name, value in holdings.items():
        if name == source:
            status = "source"
        elif name not in universe:
            status = "outside_sample"
        elif not paths[name]:
            status = "no_path_found"
        else:
            status = "direct" if any(len(p)==1 for p in paths[name]) else "indirect"
        items.append(dict(symbol=name, value=value, status=status, paths=paths[name]))
    totals = {key:round(sum(i["value"] for i in items if i["status"]==key),2)
              for key in ("source","direct","indirect","outside_sample","no_path_found")}
    # Reverse index highlights shared customers whose orders touch several holdings.
    shared = defaultdict(set)
    for link in links:
        if link["supplier"] in holdings:
            shared[link["customer"]].add(link["supplier"])
    concentrations = [dict(customer=customer, suppliers=sorted(suppliers),
                           holding_value=round(sum(holdings[s] for s in suppliers),2))
                      for customer,suppliers in shared.items() if len(suppliers)>1]
    concentrations.sort(key=lambda x:(-x["holding_value"],x["customer"]))
    return dict(source=source, depth=depth, shared_customers=concentrations, currency="INR", holdings=items, totals=totals,
                linked_supplier_value=round(totals["direct"]+totals["indirect"],2),
                interpretation="Historical links across reporting periods. Holding values only. No loss estimate.")
