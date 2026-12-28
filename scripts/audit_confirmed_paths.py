"""Audit the policy 'flag reachable downstream firms' on priced, named paths."""
import json
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/"documentation"
# Map a quoted security to its named chain node only when the issuer identity is known.
nodes={"SUBROS.NS":"Subros","MARUTI.NS":"Maruti Suzuki","BMW.DE":"BMW","ALV":"Autoliv",
       "F":"Ford","MGA":"Magna","6723.T":"Renesas Electronics","6902.T":"Denso","7203.T":"Toyota"}
cases={r["id"]:r for r in json.loads((ROOT/"data/confirmed_disruptions.json").read_text())}
outcomes=pd.read_csv(DOC/"confirmed-case-outcomes.csv")
rows=[]
for r in outcomes.itertuples():
    chain=cases[r.case]["chain"]
    if any(n.startswith("Unidentified") for n in chain): continue
    depth=chain.index(nodes[r.symbol])
    if depth==0 or pd.isna(r.underperformed): continue
    rows.append(dict(case=r.case,kind=r.kind,symbol=r.symbol,depth=depth,outcome=int(r.underperformed),
                     one_hop=int(depth==1),all_hops=1,excess_pp=r.excess_pp))
audit=pd.DataFrame(rows)
audit.to_csv(DOC/"confirmed-path-warnings.csv",index=False)
print(audit.to_string(index=False))
print(audit.groupby(["kind","depth"]).outcome.agg(["sum","count"]))
