"""Combine exchange snapshots by valid ISIN while retaining every unmatched row."""
import json
import pandas as pd
from .sources import out

def rights_entitlements(frame):
    """Recognize exchange rights symbols, including repeat-issue -RE1/-RE2."""
    suffix = r"-RE[0-9]*(?:$| / )"
    return (frame.NSE.str.contains(suffix, regex=True) |
            (frame.BSE_group.str.contains(r"(?:^| / )R(?:$| / )", regex=True) &
             frame.BSE_ID.str.contains(suffix, regex=True)))

def build(out=out, destination=None):
    chunks=[]
    for f,board in [("nse.csv","Main"),("sme.csv","SME")]:
        a=pd.read_csv(out/f,skipinitialspace=True,dtype=str,keep_default_na=False)
        a.columns=a.columns.str.replace("_"," ")
        chunks.append(pd.DataFrame(dict(ISIN=a["ISIN NUMBER"],Company=a["NAME OF COMPANY"],
                        NSE=a.SYMBOL,Board=board,NSE_status="Trading list")))
    for i in range(2):
        for a in pd.read_excel(out/f"susp{i}.xlsx",sheet_name=None,dtype=str).values():
            a.columns=a.columns.str.strip()
            a=a.dropna(subset=["Symbol"])
            name=next(c for c in a if "Company" in c)
            chunks.append(pd.DataFrame(dict(ISIN=a.ISIN,Company=a[name],NSE=a.Symbol,NSE_status="Suspension report")))
    for status in ("Active","Suspended"):
        b=pd.DataFrame(json.loads((out/(status+".json")).read_text(encoding="utf8")))
        chunks.append(pd.DataFrame(dict(ISIN=b.ISIN_NUMBER,Company=b.Scrip_Name,BSE=b.SCRIP_CD,
                                        BSE_group=b.GROUP,BSE_ID=b.scrip_id,BSE_status=b.Status)))
    combined=pd.concat(chunks,ignore_index=True).fillna("").apply(lambda c:c.astype(str).str.strip())
    valid=combined.ISIN.str.fullmatch(r"IN[A-Z0-9]{9}[0-9]")
    combined["key"]=combined.ISIN.where(valid,"row"+combined.index.astype(str))
    combined["Records"]=1
    def unique(s):
        return " / ".join(x for x in s.unique() if x)
    catalogue=combined.groupby("key",sort=False).agg({c:("first" if c in ["Company","ISIN"] else "sum" if c=="Records" else unique)
                                                    for c in combined if c!="key"})
    sectors=pd.read_csv(out/"total.csv").set_index("ISIN Code").Industry
    catalogue["Sector"]=catalogue.ISIN.map(sectors).fillna("Unclassified")
    catalogue["Type"]=catalogue.ISIN.str[:3].map({"INE":"Company security","INF":"Fund unit"}).fillna("Other / check identifier")
    catalogue.loc[rights_entitlements(catalogue),"Type"]="Rights entitlement"
    catalogue["Active"]=catalogue.NSE_status.str.contains("Trading list")|catalogue.BSE_status.str.contains("Active")
    assert catalogue.Records.sum()==len(combined)
    print(len(combined),len(catalogue),catalogue.groupby(["Active","Type"]).size(),catalogue.Sector.ne("Unclassified").sum())
    result=catalogue.sort_values("Company",key=lambda s:s.str.lower()).reset_index(drop=True)
    if destination is not None:result.to_csv(destination,index=False)
    return result

if __name__=="__main__":
    print("Use python -m src.refresh for a complete update")

