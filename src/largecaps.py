from src.sector_prices import DATA,yf,pd,np,ROOT
if __name__=="__main__":
    yf.set_tz_cache_location(str(ROOT/".cache"))
    a=pd.read_csv(DATA/"expanded.csv",index_col=0,parse_dates=True)
    tickers="RELIANCE HDFCBANK ICICIBANK TCS INFY SBIN ITC HINDUNILVR BHARTIARTL LT KOTAKBANK AXISBANK WIPRO HCLTECH TECHM TATASTEEL TITAN SUNPHARMA NTPC POWERGRID ONGC COALINDIA NESTLEIND ULTRACEMCO GRASIM JSWSTEEL INDUSINDBK HINDALCO TATAPOWER DLF DRREDDY CIPLA BAJFINANCE BAJAJFINSV SBILIFE HDFCLIFE ETERNAL INDIGO TRENT IRCTC PNB IEX LICI BEL HAL".split()
    ids=[s+".NS" for s in tickers if s not in a]
    df=yf.download(ids,start="2019-01-01",end="2026-01-01",threads=4,progress=False,auto_adjust=False,timeout=12)["Adj Close"].reindex(a.index)
    df.columns=df.columns.str.removesuffix(".NS")
    df=df.where(np.isfinite(df)&(df>0)).dropna(axis=1)
    print(len(df.columns))
    df.to_csv(DATA/"largecaps.csv",index_label="Date")
