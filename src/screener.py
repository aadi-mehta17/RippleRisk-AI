"""One observation per equity and venue on that venue's latest recorded date."""
import pandas as pd
from .storage import DATA


def screen(directory,venue):
    df=pd.read_parquet(DATA/"closes.parquet",filters=[("Exchange","=",venue)],
                       columns=["ISIN","TradDt","ClsPric","TtlTradgVol"])
    days=sorted(df.TradDt.unique())
    if len(days)<21:
        raise ValueError("Need 21 exchange sessions")
    status=directory.NSE_status.str.contains("Trading list") if venue=="NSE" else directory.BSE_status.eq("Active")
    selected=directory.loc[status & directory.Type.isin(["Company security","Alternate equity"]),
                           ["ISIN","Company","Sector","NSE","BSE","SectorSource"]]
    last=df.loc[df.TradDt==days[-1]].merge(selected,on="ISIN",validate="one_to_one")
    for n in (1,5,20):
        past=df.loc[df.TradDt==days[-1-n]].set_index("ISIN").ClsPric
        last[f"change_{n}"]=last.ClsPric/last.ISIN.map(past)-1
    return last.rename(columns={"TradDt":"date","ClsPric":"close","TtlTradgVol":"volume"})


def breadth(frame):
    changes=frame.change_1.dropna()
    return dict(date=frame.date.max(),traded=len(frame),advances=int(changes.gt(0).sum()),
                declines=int(changes.lt(0).sum()),flat=int(changes.eq(0).sum()),
                missing=int(frame.change_1.isna().sum()))
