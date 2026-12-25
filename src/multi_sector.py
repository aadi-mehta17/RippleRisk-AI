"""Pooled 218-stock research study. Fit only on completed earlier outcomes."""
import json
from hashlib import sha256
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score
from threadpoolctl import threadpool_limits
from .extension import original,DATA,ROOT

FIELDS=["return5","return20","relative20","volatility20","tracking60","downside40","drawdown60","correlation60"]
MODELS={"basic":FIELDS[:4],"tracking":["tracking60"],"expanded":FIELDS}
OUT=ROOT/"models"
TARGET="20-session return more than 5 percentage points below the equal-weight mean of the other 217 stocks"


def peers(r):
    return r.rsub(r.sum(axis=1,min_count=r.shape[1]),axis=0)/(r.shape[1]-1)


def design(p):
    if not p.index.is_unique or not p.index.is_monotonic_increasing or not p.columns.is_unique or p.shape[1]<2:
        raise ValueError("Invalid price panel")
    if not np.isfinite(p).all().all() or (p<=0).any().any():
        raise ValueError("Invalid price")
    daily=p.pct_change(fill_method=None)
    bench=peers(daily)
    active=daily-bench
    month=p.pct_change(20,fill_method=None)
    relative=month-peers(month)
    matrices=[p.pct_change(5,fill_method=None),month,relative,daily.rolling(20).std(),
              active.rolling(60).std(),active.clip(upper=0).pow(2).rolling(40).mean().pow(.5),
              p/p.rolling(60).max()-1,daily.rolling(60).corr(bench)]
    df=pd.DataFrame({key:mat.stack() for key,mat in zip(FIELDS,matrices)})
    df.index.names=["date","symbol"]
    df["excess"]=relative.shift(-20).stack()
    df["end"]=df.index.get_level_values(0).map(p.index.to_series().shift(-20))
    return df.replace([np.inf,-np.inf],np.nan).dropna(subset=FIELDS)


def fit(data,year,key):
    past=data[data.end<pd.Timestamp(year,1,1)]
    y=past.excess.lt(-.05)
    if key=="constant":
        return float(y.mean())
    return make_pipeline(StandardScaler(),LogisticRegression(max_iter=300)).fit(past[MODELS[key]],y)


def evaluate(data,year):
    dates=data.index.get_level_values(0)
    test=data[(dates.year==year)&(data.end.dt.year==year)]
    y=test.excess.lt(-.05).astype(int)
    pred=pd.DataFrame({"actual":y})
    metrics={}
    for name in ["constant",*MODELS]:
        model=fit(data,year,name)
        pred[name]=model if name=="constant" else model.predict_proba(test[MODELS[name]])[:,1]
        s=pred[name]
        metrics[name]=dict(brier=float(((y-s)**2).mean()),average_precision=float(average_precision_score(y,s)),
                          alerts=int((s>=.5).sum()),hits=int(y[s>=.5].sum()))
    return metrics,pred


def review_budget(rows, names, fraction=0.10):
    """Rank within each date at a fixed review budget, splitting ties evenly."""
    if not 0 < fraction <= 1 or rows.empty:
        raise ValueError("A valid review fraction and evaluation rows are required")
    reviewed = 0
    positives = float(rows.actual.sum())
    hits = dict.fromkeys(names, 0.0)
    for _, session in rows.groupby(level=0,sort=False):
        k = max(1,int(np.ceil(fraction*len(session))))
        reviewed += k
        for name in names:
            scores = session[name]
            boundary = scores.nlargest(k).iloc[-1]
            above, tied = scores.gt(boundary), scores.eq(boundary)
            tied_weight = (k-int(above.sum()))/int(tied.sum())
            hits[name] += float(session.actual[above].sum() + tied_weight*session.actual[tied].sum())
    return {"fraction":fraction,"reviewed":reviewed,"positives":int(positives),
            "results":{name:{"precision":count/reviewed,
                            "event_capture":count/positives if positives else None}
                       for name,count in hits.items()}}


def explain(model,last,fields):
    scale,estimator=model.steps[0][1],model.steps[-1][1]
    transformed=scale.transform(last[fields])
    impacts=transformed*estimator.coef_[0]
    prob=model.predict_proba(last[fields])[:,1]
    return {sym:dict(score=float(prob[i]),base_log_odds=float(estimator.intercept_[0]),
                     contributions=dict(zip(fields,impacts[i].tolist())),
                     inputs=last.loc[sym,fields].to_dict()) for i,sym in enumerate(last.index)}


def uncertainty(rows, selected, length=20):
    """Resample consecutive trading dates together with the full cross section."""
    loss=lambda name: (rows.actual-rows[name])**2
    gain=(loss("constant")-loss(selected)).groupby(level=0).mean().to_numpy()
    n=len(gain)
    if not 1 <= length <= n:
        raise ValueError("Invalid date block length")
    rng=np.random.default_rng(42)
    starts=rng.integers(0,n,size=(5000,(n+length-1)//length))
    idx=(starts[:,:,None]+np.arange(length))%n
    means=gain[idx.reshape(len(starts),-1)[:,:n]].mean(axis=1)
    return dict(block_dates=length,replicates=len(means),mean_gain=float(gain.mean()),
                percentile_95=np.quantile(means,[.025,.975]).tolist())


def run():
    p=original()
    train=design(p)
    with threadpool_limits(limits=1):
        annual={str(y):evaluate(train,y)[0] for y in range(2021,2026)}
        means={k:float(np.mean([m[k]["brier"] for m in annual.values()])) for k in ["constant",*MODELS]}
        selected=min(MODELS,key=means.get)
        extension=pd.read_csv(DATA/"extension.csv",index_col=0,parse_dates=True)
        new=extension.loc["2026",p.columns].drop(pd.Timestamp("2026-01-15"),errors="ignore")
        combined=pd.concat([train,design(new)])
        scores,rows=evaluate(combined,2026)
        model=fit(train,2026,selected)
        last=combined.loc[new.index[-1]]
        explanations=explain(model,last,MODELS[selected])
    dates=rows.index.get_level_values(0)
    scale,logit=model.steps[0][1],model.steps[-1][1]
    params=dict(fields=MODELS[selected],mean=scale.mean_.tolist(),scale=scale.scale_.tolist(),
                coefficients=logit.coef_[0].tolist(),intercept=float(logit.intercept_[0]))
    report=dict(parameters=params,brier_gain=[uncertainty(rows,selected,k) for k in (20,40)],target=TARGET,selected=selected,annual=annual,validation=means,test=scores,
        review_budget=review_budget(rows,["constant",selected]),
        symbols=len(explanations),test_rows=len(rows),dates=dates.nunique(),first=str(dates.min().date()),
        last=str(dates.max().date()),as_of=str(new.index[-1].date()),exploratory=True,
        extension_sha256=sha256((DATA/"extension.csv").read_bytes()).hexdigest())
    for name,value in [("multi_sector",report),("explanations",explanations)]:
        (OUT/(name+".json")).write_text(json.dumps(value,indent=2,allow_nan=False))
    rows.to_csv(OUT/"multi_predictions.csv")
    print({k:v for k,v in report.items() if k!="annual"})


if __name__=="__main__":run()
