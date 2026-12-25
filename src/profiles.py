"""Match dated secondary sectors cautiously. Prefer exchange ISIN matches."""
from pathlib import Path
import re
from difflib import SequenceMatcher
import pandas as pd

from .daily import DATA

PROFILES=DATA/"profiles"
MASTER=DATA/"raw/master.csv"

def normalize(value):
    return re.sub(r"[^a-z0-9]","",re.sub(r"\b(limited|ltd|the|india|pvt|private)\b","",value.lower()))

def fallback(d):
    m=pd.read_csv(MASTER,dtype=str,keep_default_na=False).set_index("BSE Code")
    m=m.loc[~m.index.duplicated() & (m.index!="")]
    b=m.reindex(d.BSE).set_axis(d.index)
    ok=[bool(x and y) and SequenceMatcher(None,normalize(x),normalize(y)).ratio()>=.86 for x,y in zip(d.Company,b["Issuer Name"].fillna(""))]
    return b["Industry Name"].where(ok).replace({"-":"","Oil, Gas & Consumable Fuels":"Oil Gas & Consumable Fuels","Media, Entertainment & Publication":"Media Entertainment & Publication"}).fillna("")

