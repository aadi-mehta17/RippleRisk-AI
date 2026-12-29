"""Reconcile reference data and cash market observations without filling missing prices."""
import json
from datetime import date
from pathlib import Path
import pandas as pd
from .daily import DAILY, DATA
from .profiles import fallback, normalize
from .directory import rights_entitlements

def apply_issuer_reviews(directory, reviews):
    """Promote only unresolved/provisional labels with exact issuer identity."""
    records = pd.read_csv(reviews, dtype=str, keep_default_na=False).set_index("ISIN", verify_integrity=True)
    changed = 0
    eligible = directory.Sector.eq("Unclassified") | directory.SectorSource.str.contains("provisional")
    for index, row in directory[eligible & directory.ISIN.isin(records.index)].iterrows():
        evidence = records.loc[row.ISIN]
        if (normalize(evidence.Company) == normalize(row.Company) and evidence.Sector and
                evidence.Evidence.startswith("https://") and evidence.Period):
            directory.loc[index, ["Sector", "Industry", "SectorSource", "Evidence"]] = [
                evidence.Sector, evidence.Industry, "Issuer disclosure · reviewed", evidence.Evidence]
            changed += 1
    return changed


def classify(d, raw):
    vendor=pd.read_csv(raw/"market.csv",dtype=str,keep_default_na=False)
    vendor=vendor[vendor["isin"].ne("") & vendor.sector.ne("")]
    counts=vendor.groupby("isin").sector.nunique()
    vendor=vendor[vendor["isin"].isin(counts[counts==1].index)].drop_duplicates("isin").set_index("isin")
    indices=pd.concat([pd.read_csv(raw/f) for f in ("total.csv","emerge.csv")])
    indices=indices.drop_duplicates("ISIN Code").set_index("ISIN Code")
    d["IndexSector"]=d.ISIN.map(indices.Industry).fillna("")
    d["VendorSector"]=d.ISIN.map(vendor.sector).fillna("")
    d["Industry"]=d.ISIN.map(vendor.industry).fillna("")
    d["SectorSource"]="Pending"
    d["Sector"]="Unclassified"
    def put(labels,source):
        mask=d.Sector.eq("Unclassified") & labels.fillna("").ne("")
        d.loc[mask,"Sector"]=labels[mask]
        d.loc[mask,"SectorSource"]=source
    put(d.IndexSector,"NSE Indices · ISIN")
    bse_path=DATA/"bse_sector_review.csv"
    if bse_path.exists():
        bse=pd.read_csv(bse_path,dtype=str,keep_default_na=False).set_index(["ISIN","BSE"],verify_integrity=True)
        for i,r in d[d.Sector.eq("Unclassified") & d.BSE.ne("")].iterrows():
            key=r.ISIN,r.BSE
            if key in bse.index:
                evidence=bse.loc[key]
                d.loc[i,["Sector","Industry","SectorSource"]]=[evidence.Sector,evidence.Industry,"BSE · ISIN"]
    put(d.VendorSector,"TradingView · ISIN")
    issuer_path=DATA/"issuer_sector_review.csv"
    if issuer_path.exists():
        issuer=pd.read_csv(issuer_path,dtype=str,keep_default_na=False).set_index("ISIN",verify_integrity=True)
        for i,r in d[d.Sector.eq("Unclassified") & d.ISIN.isin(issuer.index)].iterrows():
            evidence=issuer.loc[r.ISIN]
            if normalize(evidence.Company)==normalize(r.Company) and evidence.Evidence.startswith("https://"):
                d.loc[i,["Sector","Industry","SectorSource"]]=[evidence.Sector,evidence.Industry,"Issuer disclosure · reviewed"]
    put(fallback(d).where(d.Type.eq("Company security")),"Community list · provisional")
    file=DATA/"raw/yahoo_sector.json"
    if file.exists():
        info=json.loads(file.read_text())
        for i,r in d[d.Sector.eq("Unclassified") & d.ISIN.isin(info)].iterrows():
            symbol,name,sector,industry=info[r.ISIN]
            if normalize(name)==normalize(r.Company) and symbol in (r.NSE+".NS",r.BSE_ID+".BO"):
                d.loc[i,["Sector","Industry","SectorSource"]]=[sector,industry,"Yahoo Finance · ticker and name"]
    review=pd.read_csv(DATA/"sector_review.csv").set_index("ISIN")
    put(d.ISIN.map(review.Sector),"Business description · provisional")
    d["Evidence"]=d.ISIN.map(review.Evidence).where(d.SectorSource.str.startswith("Business"),"").fillna("")
    if issuer_path.exists():
        mask=d.SectorSource.eq("Issuer disclosure · reviewed")
        d.loc[mask,"Evidence"]=d.loc[mask,"ISIN"].map(issuer.Evidence)
    if bse_path.exists():
        for i,r in d[d.SectorSource.eq("BSE · ISIN")].iterrows():
            d.at[i,"Evidence"]=bse.loc[(r.ISIN,r.BSE),"Evidence"]
    rights=rights_entitlements(d)
    d.loc[rights,"Type"]="Rights entitlement"
    # Alternate IN9 equity classes are distinct securities. Never combine prices.
    alternate=d.ISIN.str.startswith("IN9") & d.Type.str.startswith("Other")
    d.loc[alternate,"Type"]="Alternate equity"
    for i in d[alternate & d.Sector.eq("Unclassified")].index:
        issuer="INE"+d.at[i,"ISIN"][3:7]
        base=d[d.ISIN.str.startswith(issuer) & d.Type.eq("Company security") &
               d.Company.map(normalize).eq(normalize(d.at[i,"Company"]))]
        if base.Sector.nunique()==1 and base.Sector.iloc[0]!="Unclassified":
            d.loc[i,["Sector","SectorSource"]]=[base.Sector.iloc[0],"Issuer class · provisional"]
    overrides={
        "523031":("A D S Diagnostics Ltd","Healthcare","https://www.moneycontrol.com/company-facts/adsdiagnostic/listing/ADS"),
        "531562":("Pushpsons Industries Ltd","Textiles","https://www.pushpsons.com/Annual%20Report2023-24.pdf#page=58"),
        "710012":("Midaas Fashions Ltd","Process Industries",""),
        "539515":("Quint Digital Limited","Media Entertainment & Publication","https://stockanalysis.com/quote/bom/539515/company/"),
        "710058":("Quint Digital Ltd","Media Entertainment & Publication","https://stockanalysis.com/quote/bom/539515/company/")}
    for code,(name,sector,url) in overrides.items():
        mask=d.BSE.eq(code)&d.Company.eq(name)&~d.SectorSource.eq("BSE · ISIN")
        d.loc[mask,["Sector","SectorSource","Evidence","Industry"]]=[sector,"BSE code review · provisional",url,""]
    return d


def prices(d):
    files=sorted(DAILY.glob("*.csv.gz"))
    frames=[pd.read_csv(f,dtype={"FinInstrmId":str,"ISIN":str},keep_default_na=False) for f in files]
    if not frames:raise ValueError("No daily files")
    daily=pd.concat(frames,ignore_index=True)
    daily=daily[daily.TtlTradgVol.gt(0)&daily.ISIN.str.fullmatch(r"IN[A-Z0-9]{9}[0-9]")].copy()
    # Ignore alternate settlement rows when a regular-market record exists.
    daily["regular"]=daily.SctySrs.isin(["EQ","BE","SM","ST","BZ","SZ"])
    daily=daily.sort_values(["regular","TtlTradgVol"],ascending=False).drop_duplicates(["TradDt","Exchange","ISIN"])
    daily=daily.sort_values(["ISIN","Exchange","TradDt"]).drop(columns="regular")
    d["PriceDays"]=d.ISIN.map(daily.groupby("ISIN").TradDt.nunique()).fillna(0).astype(int)
    d["LastTrade"]=d.ISIN.map(daily.groupby("ISIN").TradDt.max()).fillna("")
    d["Snapshot"]=date.today().isoformat()
    active=d[d.Active.astype(str).eq("True") & d.Type.isin(["Company security","Alternate equity"])]
    cols=["ISIN","Company","NSE","BSE","Sector","SectorSource","PriceDays","LastTrade"]
    gaps=active[active.Sector.eq("Unclassified")|active.PriceDays.eq(0)]
    stats=dict(snapshot=str(date.today()),active=len(active),classified=int(active.Sector.ne("Unclassified").sum()),
               recent=int(active.PriceDays.gt(0).sum()),by_source=active.SectorSource.value_counts().to_dict(),
               start=daily.TradDt.min(),end=daily.TradDt.max(),sessions=daily.groupby("Exchange").TradDt.nunique().to_dict())
    stats["venue_end"]=daily.groupby("Exchange").TradDt.max().to_dict()
    stats["latest_session"]=int(active.LastTrade.eq(stats["end"]).sum())
    stats["older_than_30_days"]=int((active.LastTrade.ne("") &
        active.LastTrade.lt(str((pd.Timestamp(stats["end"])-pd.Timedelta(days=30)).date()))).sum())
    print(stats)
    return daily,gaps[cols],stats


def save(d,folder):
    daily,gaps,stats=prices(d)
    folder.mkdir(exist_ok=True,parents=True)
    # Keep trading records that cannot safely be attached to current identifiers for review.
    latest=daily[daily.TradDt.eq(daily.Exchange.map(stats["venue_end"]))]
    check=latest[latest.ISIN.str.startswith(("INE","IN9")) & (
        (latest.Exchange.eq("NSE") & latest.SctySrs.isin(["EQ","BE","BZ","SM","ST","SZ"])) |
        (latest.Exchange.eq("BSE") & latest.SctySrs.isin(["A","B","X","XT","T","Z","M","MT","MS","P","ZP","TS"])))]
    check[~check.ISIN.isin(d.ISIN)].to_csv(folder/"unmatched_trades.csv",index=False)
    daily.to_parquet(folder/"closes.parquet",index=False)
    gaps.to_csv(folder/"gaps.csv",index=False)
    (folder/"coverage.json").write_text(json.dumps(stats,indent=2))
    d.to_csv(folder/"directory.csv",index=False)

if __name__=="__main__":
    d=pd.read_csv(DATA/"directory.csv",dtype=str,keep_default_na=False)
    save(classify(d,DATA/"raw"),DATA/"stage")
