"""Historical diagnostics and constrained, long-only allocation comparison."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.covariance import LedoitWolf
from threadpoolctl import threadpool_limits


def diagnostics(returns, weights):
    """Fixed shares at inception. No daily rebalancing."""
    growth=(1+returns).cumprod().to_numpy()@weights
    values=np.r_[1.,growth]
    daily=np.diff(values)/values[:-1]
    losses=-daily
    tail_count=max(1,int(np.ceil(.05*len(losses))))
    tail=np.sort(losses)[-tail_count:]
    return {"total_return":float(values[-1]-1),
            "annual_volatility":float(np.std(daily,ddof=1)*np.sqrt(252)),
            "max_drawdown":float(np.max(1-values/np.maximum.accumulate(values))),
            "worst_day":float(daily.min()),"historical_var95":float(np.quantile(losses,.95)),
            "historical_es95":float(tail.mean()),"tail_observations":tail_count}


def analyze(prices, holdings, cap=1.0):
    if not 2<=len(holdings)<=100 or not 0<cap<=1 or cap*len(holdings)<1-1e-10:
        raise ValueError("Use 2–100 stocks and a maximum weight that can reach 100% in total.")
    if not prices.columns.is_unique or not prices.index.is_monotonic_increasing or prices.index.has_duplicates:
        raise ValueError("Repeated identifiers or unordered dates")
    amount=pd.Series(holdings,dtype=float)
    if not np.isfinite(amount).all() or (amount<=0).any() or not amount.index.isin(prices.columns).all():
        raise ValueError("Enter positive values for stocks with adjusted prices.")
    p=prices[amount.index]
    if not np.isfinite(p).all().all() or (p<=0).any().any():
        raise ValueError("Incomplete adjusted prices")
    r=p.pct_change(fill_method=None).iloc[1:]
    train=r.loc[r.index.year<=2024]
    test=r.loc[r.index.year==2025]
    if len(train)<250 or len(test)<200:
        raise ValueError("Insufficient history")
    current=(amount/amount.sum()).to_numpy()
    equal=np.full(len(amount),1/len(amount))
    with threadpool_limits(limits=1):
        cov=LedoitWolf().fit(train).covariance_*252
        fit=minimize(lambda w:w@cov@w,equal,method="SLSQP",jac=lambda w:2*cov@w,
                     bounds=[(0,cap)]*len(amount),
                     constraints=[{"type":"eq","fun":lambda w:w.sum()-1,"jac":lambda w:np.ones(len(w))}],
                     options={"ftol":1e-11,"maxiter":500})
    if not fit.success or abs(fit.x.sum()-1)>1e-6 or fit.x.min() < -1e-7 or fit.x.max()>cap+1e-7:
        raise ValueError("No feasible allocation found")
    candidate=np.maximum(0,fit.x)
    candidate/=candidate.sum()
    allocations={"entered":current,"equal":equal,"min_variance":candidate}
    results={}
    for key,w in allocations.items():
        results[key]=dict(weights=dict(zip(amount.index,w.tolist())),
            training_volatility=float(np.sqrt(w@cov@w)),
            effective_holdings=float(1/(w@w)),evaluation=diagnostics(test,w))
    corr=train.corr()
    pairs=[dict(a=a,b=b,correlation=float(corr.at[a,b])) for i,a in enumerate(amount.index)
           for b in amount.index[i+1:] if np.isfinite(corr.at[a,b])]
    return dict(training="2019–2024",evaluation_year=2025,comparison=results,
                strongest_pairs=sorted(pairs,key=lambda row:-row["correlation"])[:5],
                turnover=float(np.abs(candidate-current).sum()/2),cap=cap,
                note="Historical comparison using the selected surviving stocks. Excludes fees, taxes and trading constraints. No recommendation.")
