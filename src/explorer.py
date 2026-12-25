"""Directory filters and locally calculated price scenarios."""
import pandas as pd
import json
import streamlit as st
from .data_collection import ROOT


@st.cache_data
def load_directory(version):
    d = pd.read_csv(ROOT/"data/directory.csv", dtype=str, keep_default_na=False)
    d["Exchange"] = d.apply(lambda r: "NSE + BSE" if r.NSE and r.BSE else "NSE" if r.NSE else "BSE",axis=1)
    d["Search"] = d[["Company","NSE","BSE","BSE_ID","ISIN"]].agg(" ".join,axis=1).str.casefold()
    return d


@st.cache_data(max_entries=64)
def recent_history(isin, version):
    return pd.read_parquet(ROOT/"data/closes.parquet",filters=[("ISIN","=",isin)])


def directory_page(d, stocks, money):
    stats=json.loads((ROOT/"data/coverage.json").read_text())
    d["PriceDays"]=d.PriceDays.astype(int)
    active = (d.Active=="True") & d.Type.isin(["Company security","Alternate equity"])
    available = d.NSE.isin(stocks) & d.NSE_status.str.contains("Trading list")
    sectors = sorted(set(d.Sector)-{"Unclassified"})
    st.html(f"""<div class="market">
    <div class="eyebrow">INDIAN EQUITIES &nbsp; / &nbsp; NSE + BSE</div>
    <div class="headline">Find a stock. Test a price drop.</div>
    <div class="intro">Search both exchanges, select a company and see what a fall in price could cost you.</div>
    <div class="facts"><div><strong>{active.sum():,}</strong> active company securities</div>
    <div><strong>{stats["recent"]:,}</strong> with recorded trades</div><div><strong>{len(stocks)}</strong> seven-year histories</div></div></div>""")
    st.caption(f"Directory checked {stats['snapshot']} · Exchange closes through {stats['end']} · * Provisional sector · Multiple classification systems")
    with st.container(border=True,key="directory"):
        a,b,c = st.columns([2.2,1,1.35])
        q = a.text_input("Search stocks",placeholder="Try Reliance, TCS, 500325 or an ISIN",key="market_search",icon=":material/search:").strip().casefold()
        exchange = b.selectbox("Exchange",["Both exchanges","NSE","BSE","Dual listings"],key="market_exchange")
        sector = c.selectbox("Sector",["All sectors"]+sectors+["Unclassified"],key="market_sector")
        scope = st.radio("Coverage",["Active companies","All records","Latest session","No prices","Historical simulation","Suspension records","SME"],horizontal=True,key="market_scope",label_visibility="collapsed")
        mask = d.Search.str.contains(q,regex=False)
        if scope=="Active companies" and exchange=="NSE":
            mask &= d.NSE_status.str.contains("Trading list")
        elif scope=="Active companies" and exchange=="BSE":
            mask &= d.BSE_status.str.contains("Active")
        if exchange=="Dual listings":
            mask &= d.Exchange.eq("NSE + BSE")
        elif exchange!="Both exchanges":
            mask &= d[exchange].ne("")
        if sector!="All sectors":
            mask &= d.Sector.eq(sector)
        if scope=="Active companies":
            mask &= active
        elif scope=="Latest session":
            mask &= active & d.LastTrade.eq(stats["end"])
        elif scope=="No prices":
            mask &= active & d.PriceDays.eq(0)
        elif scope=="Historical simulation":
            mask &= available
        elif scope=="Suspension records":
            mask &= d.NSE_status.str.contains("Suspension") | d.BSE_status.str.contains("Suspended")
        elif scope=="SME":
            mask &= d.Board.eq("SME") | d.get("BSE_group",pd.Series("",index=d.index)).isin(["M","MT","MS"])
        result = d.loc[mask].copy()
        result["Order"] = (~available[mask]).astype(int)+2*(~active[mask]).astype(int)
        if q:
            result.loc[result.NSE.str.casefold().eq(q)|result.BSE.eq(q)|result.BSE_ID.str.casefold().eq(q),"Order"]=-1
        result=result.sort_values(["Order","Company"],key=lambda x:x.str.lower() if x.name=="Company" else x)
        st.caption(f"{len(result):,} of {len(d):,} records · Select a row for sources, recent prices and a loss calculation.")
        if len(result):
            result["History"]=available.loc[result.index].map({True:"2019–25",False:"—"})
            result["Last close"]=result.LastTrade.replace("","—")
            result["Sector label"]=result.Sector.where(~result.SectorSource.str.contains("provisional"),result.Sector+" *")
            show=["Company","NSE","BSE","Sector label","Last close"]
            event=st.dataframe(result[show].rename(columns={"NSE_status":"NSE status","BSE_status":"BSE status","BSE_ID":"BSE symbol"}),
                hide_index=True,width="stretch",height=255,on_select="rerun",selection_mode="single-row",
                column_config={"Company":st.column_config.TextColumn(width="medium")},
                key=f"grid_{q}_{scope}_{exchange}_{sector}")
            pos=event.selection.rows[0] if event.selection.rows else 0
            row=result.iloc[pos]
            st.caption("Selected company" if event.selection.rows else "Preview of the first match")
            st.subheader(row.Company)
            st.caption(f"{row.Exchange}  ·  {row.ISIN or 'ISIN unavailable'}  ·  {row.Sector}  ·  {row.Type}")
            st.caption(f"NSE · {row.NSE or '—'} {row.NSE_status}    |    BSE · {row.BSE_ID} {row.BSE or '—'} {row.BSE_status}")
            st.caption(f"Sector source · {row.SectorSource}" + (f"  /  Industry · {row.Industry}" if row.Industry else ""))
            if row.Evidence:
                st.link_button("Check classification source",row.Evidence)
            if row.PriceDays and row.LastTrade<stats["end"]:
                st.warning(f"Last matched trade on {row.LastTrade}. No trade matched the latest session on {stats['end']}.")
            if row.PriceDays:
                with st.expander(f"Recent closing prices · {row.PriceDays} trading dates",expanded=False):
                    trades=recent_history(row.ISIN,(ROOT/"data/closes.parquet").stat().st_mtime_ns)
                    chart=trades.pivot(index="TradDt",columns="Exchange",values="ClsPric")
                    chart.index=pd.to_datetime(chart.index)
                    st.line_chart(chart,y_label="Closing price (INR)")
                    st.caption("Exchange closes are unadjusted. Corporate actions can create price jumps. Missing trades are left blank.")
                    st.dataframe(chart.tail(5).sort_index(ascending=False))
            elif row.Active=="True":
                st.caption("No matching trades for this identifier in the downloaded period.")
            if row.Active=="True" and row.Type in ("Company security","Alternate equity"):
                left,right=st.columns([1.6,1])
                with left:
                    x,y=st.columns(2)
                    amount=x.number_input("Investment (₹)",0,100000000,100000,5000)
                    fall=y.slider("Assumed price drop",0,100,10,format="%d%%")
                    st.caption("Simple what-if calculation. No price forecast, fees or taxes.")
                with right:
                    st.html(f'<div class="quick">Hypothetical loss <b>{money(amount*fall/100)}</b> Remaining value  ·  {money(amount*(1-fall/100))}</div>')
                if row.History!="—":
                    def open_stock():
                        st.session_state["page"]="Price history"
                        st.session_state["compare"]=row.NSE
                    st.button("View price history",on_click=open_stock,type="primary")
                else:
                    st.caption("Seven-year simulation unavailable for this listing.")
            else:
                st.info("Reference record only. Check exchange status and security type before use.")
        else:
            st.info("No results. Try a shorter name or clear the sector and exchange filters.")
    with st.expander("Coverage and data sources"):
        st.write("NSE main and SME trading lists, NSE suspension reports from December 2026, and BSE active and suspended equity lists. Choose All records for fund units, rights and records without usable identifiers. Sector names differ across providers.")
        cached=d.CachedSources.iloc[0]
        if cached:
            st.warning(f"Current refresh used saved copies of {cached}.")
        st.write("An asterisk marks provisional sector labels. The table prioritizes Nifty Total Market and SME Emerge over TradingView. Other matches use Yahoo Finance, a secondary list or business descriptions. Recent close data is separate from the adjusted 2019–2025 simulation.")
        st.json(stats)
