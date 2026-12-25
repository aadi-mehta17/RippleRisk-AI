"""Evaluate frozen December 2026 estimates once 20 later NSE sessions are available."""
import argparse
from datetime import date, timedelta
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

ROOT=Path(__file__).resolve().parents[1]


def nse_sessions(archive, as_of):
    closes=pd.read_parquet(archive,columns=["TradDt"],filters=[("Exchange","=","NSE")])
    return sorted({value for value in closes.TradDt.astype(str) if value>as_of})


def evaluate_frozen(scores, as_of, adjusted, sessions):
    if len(sessions)<20:
        raise ValueError(f"Only {len(sessions)} of 20 subsequent NSE sessions are available.")
    end=sessions[19]
    expected=[as_of,*sessions[:20]]
    if adjusted.index.has_duplicates or adjusted.columns.has_duplicates:
        raise ValueError("The adjusted-close file has duplicate dates or symbols.")
    if set(scores).difference(adjusted.columns) or not set(expected).issubset(adjusted.index):
        raise ValueError("Adjusted closes are required for all frozen symbols and all 21 dates.")
    prices=adjusted.loc[expected,list(scores)].astype(float)
    if not np.isfinite(prices.to_numpy()).all() or (prices<=0).any().any():
        raise ValueError("Every required adjusted close must be finite and positive.")
    realized=prices.iloc[-1]/prices.iloc[0]-1
    relative=realized-(realized.sum()-realized)/(len(realized)-1)
    predicted=pd.Series(scores).reindex(relative.index)
    actual=relative.lt(-.05).astype(int)
    return {"score_as_of":as_of,"outcome_date":end,"symbols":len(actual),"positive_events":int(actual.sum()),
            "brier":float(((actual-predicted)**2).mean()),
            "average_precision":float(average_precision_score(actual,predicted)) if actual.sum() else None,
            "observed_rate":float(actual.mean()),
            "scope":"Single frozen forecast date. Compare across additional dates before interpreting performance."}


def fetch_adjusted(symbols, as_of, end):
    """Retrieve future outcomes from the same adjusted-price source used in research."""
    import yfinance as yf
    yf.set_tz_cache_location(str(ROOT/".cache"))
    start=date.fromisoformat(as_of)-timedelta(days=10)
    exclusive_end=date.fromisoformat(end)+timedelta(days=1)
    blocks=[]
    for offset in range(0,len(symbols),12):
        names=[symbol+".NS" for symbol in symbols[offset:offset+12]]
        block=yf.download(names,start=str(start),end=str(exclusive_end),auto_adjust=False,threads=3,progress=False,timeout=12)["Adj Close"]
        block.columns=block.columns.str.removesuffix(".NS")
        blocks.append(block)
    adjusted=pd.concat(blocks,axis=1,verify_integrity=True).reindex(columns=symbols).sort_index()
    adjusted.index=adjusted.index.strftime("%Y-%m-%d")
    frozen=pd.read_csv(ROOT/"data/extension.csv",index_col="Date")[symbols]
    earlier=[day for day in frozen.index if day<as_of and day in adjusted.index][-5:]
    if len(earlier)<3:
        raise ValueError("Insufficient overlap to reconcile the adjusted-price source.")
    check_days=[*earlier,as_of]
    original=frozen.loc[check_days].div(frozen.loc[as_of])
    current=adjusted.loc[check_days].div(adjusted.loc[as_of])
    if not np.isfinite(current.to_numpy()).all() or not np.allclose(current,original,rtol=.002,atol=.0001):
        raise ValueError("Adjusted prices differ from the frozen overlap. Review source history before evaluation.")
    return adjusted


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adjusted",type=Path,help="CSV with Date and adjusted closes for every frozen NSE symbol")
    parser.add_argument("--refresh-adjusted",action="store_true",help="Fetch the adjusted outcome panel only after 20 later sessions")
    args=parser.parse_args()
    meta=json.loads((ROOT/"models/multi_sector.json").read_text())
    as_of=date.fromisoformat(meta["as_of"]).isoformat()
    days=nse_sessions(ROOT/"data/closes.parquet",as_of)
    if len(days)<20 or not (args.adjusted or args.refresh_adjusted):
        print(json.dumps({"score_as_of":as_of,"available_subsequent_sessions":len(days),
                          "required_sessions":20,"ready":len(days)>=20},indent=2))
        return
    rows=json.loads((ROOT/"models/explanations.json").read_text())
    result_path=ROOT/".local/frozen-model-review.json"
    if args.refresh_adjusted and not args.adjusted and result_path.exists():
        prior=json.loads(result_path.read_text())
        if prior.get("score_as_of")==as_of and prior.get("outcome_date")==days[19]:
            print(json.dumps(prior,indent=2))
            return
    adjusted=pd.read_csv(args.adjusted,index_col="Date") if args.adjusted else fetch_adjusted(list(rows),as_of,days[19])
    report=evaluate_frozen({s:r["score"] for s,r in rows.items()},as_of,adjusted,days)
    challenger_file=ROOT/"models/challenger_explanations.json"
    challenger_meta=ROOT/"models/challenger.json"
    if challenger_file.exists() and challenger_meta.exists() and json.loads(challenger_meta.read_text()).get("as_of")==as_of:
        candidates=json.loads(challenger_file.read_text())
        report["challenger"]=evaluate_frozen({s:r["score"] for s,r in candidates.items()},as_of,adjusted,days)
    if args.refresh_adjusted:
        result_path.parent.mkdir(exist_ok=True)
        stage=result_path.with_suffix(".tmp")
        stage.write_text(json.dumps(report,indent=2),encoding="utf-8")
        stage.replace(result_path)
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
