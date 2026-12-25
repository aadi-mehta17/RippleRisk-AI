"""Exploratory, expanding-window ranking and probability comparisons."""
import json
import hashlib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from .research import build, INPUT, FEATURES, split, ROOT, SYMBOLS, interval

EXTRA = ["tracking20","tracking60","tracking120","relative5",
         "downside","momentum_rank","index_vol","drawdown","relative_trend"]


def enrich(prices):
    data=build(prices).set_index("company",append=True)
    stocks=prices[SYMBOLS]
    returns=stocks.pct_change(fill_method=None)
    benchmark=prices.NIFTY_AUTO.pct_change(fill_method=None)
    relative=returns.sub(benchmark,axis=0)
    data["downside"]=relative.clip(upper=0).pow(2).rolling(40,min_periods=30).mean().pow(.5).stack()
    data["drawdown"]=(stocks/stocks.rolling(60,min_periods=50).max()-1).stack()
    data["relative_trend"]=relative.rolling(40,min_periods=30).mean().stack()
    data["momentum_rank"]=stocks.pct_change(20,fill_method=None).rank(axis=1,pct=True).stack()
    data["index_vol"]=data.index.get_level_values(0).map(benchmark.rolling(60,min_periods=50).std())
    return data.reset_index(level=1).dropna()


def predictions(data,year):
    train,test=split(data,year)
    if train.end.max() >= test.index.min():
        raise ValueError("Overlapping outcome windows")
    y=train.excess.lt(-.05)
    out=test[["company","end"]].copy()
    out["actual"]=test.excess.lt(-.05).astype(int)
    out["constant"]=y.mean()
    for key,cols in [("logistic",FEATURES),("extended",FEATURES+EXTRA)]:
        model=make_pipeline(StandardScaler(),LogisticRegression())
        model.fit(train[cols],y)
        out[key]=model.predict_proba(test[cols])[:,1]
    tree=HistGradientBoostingClassifier(max_iter=70,learning_rate=.04,max_leaf_nodes=5,
        min_samples_leaf=150,l2_regularization=5,early_stopping=False,random_state=42)
    tree.fit(train[FEATURES+EXTRA],y)
    out["boosted"]=tree.predict_proba(test[FEATURES+EXTRA])[:,1]
    out["ensemble"]=out[["logistic","extended","boosted"]].mean(axis=1)
    return out


def score(rows):
    actual=rows.actual
    result={}
    for key in rows.columns[3:]:
        p=rows[key]
        # Evaluate a fixed research review budget, separate from probability alerts.
        ranks=p.groupby(level=0).rank(ascending=False,method="first")
        result[key]={"brier":float(((actual-p)**2).mean()),
            "average_precision":float(average_precision_score(actual,p)),
            "top_two_precision":float(actual[ranks<=2].mean()) if key!="constant" else None,
            "alerts":int((p>=.5).sum()),"hits":int(actual[p>=.5].sum())}
    return result


def run():
    data=enrich(pd.read_csv(INPUT,index_col=0,parse_dates=True))
    annual={}
    history=[]
    with threadpool_limits(limits=1):
        for year in range(2021,2027):
            rows=predictions(data,year)
            if history:
                past=pd.concat(history)
                # Fit the calibration only on past out-of-fold scores and observed labels.
                calibration=LogisticRegression().fit(past[["ensemble"]],past.actual)
                rows["calibrated"]=calibration.predict_proba(rows[["ensemble"]])[:,1]
                annual[year]=score(rows)
            history.append(rows)
    pooled=pd.concat(history[1:])
    means={k:float(np.mean([s[k]["brier"] for s in annual.values()])) for k in annual[2022]}
    report=dict(exploratory=True,annual=annual,mean_brier=means,
        dataset_sha256=hashlib.sha256(INPUT.read_bytes()).hexdigest(),
        rows=len(pooled),dates=pooled.index.nunique(),pooled=score(pooled),
        deltas={k:interval(pooled,k) for k in means if k!="logistic"})
    (ROOT/"models/ensemble.json").write_text(json.dumps(report,indent=2,allow_nan=False))
    pooled.to_csv(ROOT/"models/ensemble_predictions.csv")
    print(means,report["deltas"])
    print(report["pooled"])


if __name__=="__main__":
    run()
