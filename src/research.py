"""Research comparison. Freeze selection on 2021-25 before evaluating 2026."""
import hashlib
import json
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from .backtest import split
from .preprocessing import features, FEATURES
from .data_collection import ROOT, SYMBOLS

INPUT = ROOT/"data/research_2026.csv"
SETS = {"logistic": FEATURES, "tracking": ["tracking60"],
        "multiscale": ["tracking20","tracking60","tracking120","relative20","relative5"]}


def build(prices):
    if np.isinf(prices).any().any() or prices[SYMBOLS].isna().mean().max()>.01 or (prices<=0).any().any():
        raise ValueError("Missing stock observations or invalid closes")
    returns=prices.pct_change(fill_method=None)
    relative=returns[SYMBOLS].sub(returns.NIFTY_AUTO,axis=0)
    frame=features(prices).set_index("company",append=True)
    for window in (20,60,120):
        risk=relative.rolling(window,min_periods=int(window*.75)).std()
        frame[f"tracking{window}"]=np.log(risk.clip(lower=1e-6)).stack()
    recent=prices.pct_change(5,fill_method=None)
    frame["relative5"]=recent[SYMBOLS].sub(recent.NIFTY_AUTO,axis=0).stack()
    return frame.reset_index(level=1).dropna()


def fold(data,year):
    train,test=split(data,year)
    y=train.excess.lt(-.05)
    rows=test[["company","end"]].copy()
    rows["actual"]=test.excess.lt(-.05).astype(int)
    rows["constant"]=y.mean()
    for name,cols in SETS.items():
        m=make_pipeline(StandardScaler(),LogisticRegression())
        m.fit(train[cols],y)
        rows[name]=m.predict_proba(test[cols])[:,1]
    metrics={}
    for name in ["constant",*SETS]:
        p=rows[name]
        metrics[name]=dict(brier=float(((p-rows.actual)**2).mean()),
            average_precision=float(average_precision_score(rows.actual,p)),
            alerts=int((p>=.5).sum()),hits=int(rows.actual[p>=.5].sum()))
    return metrics,rows


def interval(rows,selected):
    # Resample adjacent groups of dates, keeping all stocks together.
    diff=(rows[selected]-rows.actual)**2-(rows.logistic-rows.actual)**2
    sums=diff.groupby(level=0).agg(["sum","count"]).to_numpy()
    n=len(sums)
    starts=np.random.default_rng(42).integers(n,size=(2000,(n+19)//20))
    idx=((starts[:,:,None]+np.arange(20))%n).reshape(len(starts),-1)[:,:n]
    samples=sums[idx].sum(axis=1)
    return np.quantile(samples[:,0]/samples[:,1],[.025,.975]).tolist()


def run():
    prices=pd.read_csv(INPUT,index_col="Date",parse_dates=True)
    data=build(prices)
    validation={y:fold(data,y)[0] for y in range(2021,2026)}
    means={k:float(np.mean([v[k]["brier"] for v in validation.values()])) for k in validation[2021]}
    selected=min(means,key=means.get)
    metrics,rows=fold(data,2026)
    result=dict(dataset_sha256=hashlib.sha256(INPUT.read_bytes()).hexdigest(),
        mean_brier=means,validation=validation,selected=selected,holdout=metrics,
        rows=len(rows),dates=rows.index.nunique(),positives=int(rows.actual.sum()),
        last_outcome=str(rows.end.max().date()),brier_delta_95=interval(rows,selected))
    (ROOT/"models/research_2026.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    rows.to_csv(ROOT/"models/holdout_2026.csv")
    print({k:v for k,v in result.items() if k not in ("validation","dataset_sha256")})


if __name__=="__main__":run()

