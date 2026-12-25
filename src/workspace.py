"""Interactive research pages backed by the same functions as the REST interface."""
from contextlib import closing
from uuid import uuid4
import json
import math
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from .routes import market,model_file,news
from .screener import breadth
from .analytics import analyze
from .reports import portfolio_pdf
from .library import records,save_list
from .storage import DB,connect,initialize,version
from .extension import original


@st.cache_data(max_entries=2)
def price_panel(stamp):
    return original()


@st.cache_resource(max_entries=1)
def open_local(stamp):
    initialize()
    return True


def spreadsheet_csv(frame):
    export=frame.copy()
    def literal(value):
        if isinstance(value,str) and value.lstrip().startswith(("=", "+", "-", "@")):
            return "'"+value
        return value
    for name in export.select_dtypes(include=["object","string"]).columns:
        export[name]=export[name].map(literal)
    return export.to_csv(index=False).encode("utf-8-sig")


def screen_page():
    st.title("Market screener")
    a,b,c=st.columns([1,2,1])
    venue=a.radio("Exchange",["NSE","BSE"],horizontal=True)
    data=market(venue)
    sectors=b.multiselect("Sectors",sorted(data.Sector.unique()),placeholder="All sectors")
    n=c.selectbox("Trading sessions",[1,5,20])
    if sectors:
        data=data[data.Sector.isin(sectors)]
    summary=breadth(data)
    st.caption(f"Exchange closes on {summary['date']} · One-session breadth · Only shares traded on this date")
    for col,(name,key) in zip(st.columns(5),[("Traded","traded"),("Advanced","advances"),("Declined","declines"),("Unchanged","flat"),("No prior close","missing")]):
        col.metric(name,f"{summary[key]:,}")
    change=f"change_{n}"
    st.caption("Unadjusted prices can jump after splits or dividends. Missing comparisons remain blank. Sector labels come from different classification systems.")
    view,heat=st.tabs(["Stocks","Sector heatmap"])
    with view:
        x,y,z=st.columns([1.6,1,1])
        term=x.text_input("Search these stocks").strip()
        minimum=y.number_input("Minimum volume",0,step=1000)
        sort=z.selectbox("Order",["Gainers","Decliners","Most traded"])
        filtered=data[data.volume.ge(minimum)&(data.Company+" "+data.NSE+" "+data.BSE).str.contains(term,case=False,regex=False)]
        filtered=filtered.sort_values("volume" if sort=="Most traded" else change,ascending=sort=="Decliners")
        table=filtered[["Company",venue,"Sector","close","volume",change,"SectorSource"]].copy()
        table[change]*=100
        st.caption(f"{len(table):,} matches · Changes over {n} sessions")
        st.dataframe(table,hide_index=True,width="stretch",height=410,column_config={
            change:st.column_config.NumberColumn("Change",format="%.2f%%"),
            "close":st.column_config.NumberColumn("Close",format="₹%.2f")})
        st.download_button("Export filtered data",spreadsheet_csv(table.rename(columns={change:change+"_pct"})),"screen.csv","text/csv")
    with heat:
        group=data.groupby("Sector")[change].agg(["median","count"]).dropna().reset_index()
        if len(group):
            group["Median change"]=group["median"]*100
            fig=px.treemap(group,path=["Sector"],values="count",color="Median change",
                           color_continuous_scale=["#bc3c38","#f7f6ed","#048b72"],color_continuous_midpoint=0)
            fig.update_traces(texttemplate="%{label}<br>%{color:.2f}%")
            fig.update_layout(margin=dict(l=0,r=0,t=10,b=0))
            st.plotly_chart(fig,width="stretch")
            st.caption(f"Area shows comparable stock count. Colour shows median {n}-session price change in percent.")
            st.dataframe(group[["Sector","count","Median change"]],hide_index=True,width="stretch")
        else:
            st.info("No comparable prices for this filter.")


def filings_page():
    st.title("Company announcements")
    data=news()
    if data.empty:
        st.info("No linked exchange announcements are available.")
        return
    dates=data.groupby("venue").date.max().to_dict()
    st.caption("Saved exchange feeds · "+ "  /  ".join(f"{v} {d.replace('T',' ')}" for v,d in dates.items()))
    a,b,c=st.columns([2,1,1])
    term=a.text_input("Company or ISIN")
    venue=b.selectbox("Exchange",["Both","NSE","BSE"])
    tone=c.selectbox("Wording",["All","Neutral","Unclear","Favourable","Adverse"])
    events=st.multiselect("Event type",sorted(data.event.unique()),placeholder="All events")
    if venue!="Both":
        data=data[data.venue.eq(venue)]
    if tone!="All":
        data=data[data.tone.eq(tone)]
    if events:
        data=data[data.event.isin(events)]
    data=data[(data.company+" "+data["isin"]).str.contains(term.strip(),case=False,regex=False)]
    st.write(f"**{len(data):,} matched filings**")
    st.caption("Only filings matched to active equities are shown. Multiple exchanges can report the same event. Tags use keyword rules on feed summaries and may be wrong. Check the filing before drawing conclusions.")
    st.dataframe(data[["date","company","venue","event","tone","url"]],hide_index=True,width="stretch",height=470,
                 column_config={"url":st.column_config.LinkColumn("Source",display_text="Read filing")})


def research_page(stocks,label):
    report=model_file("multi_sector.json")
    explanations=model_file("explanations.json")
    st.title("Why did the model assign this score?")
    st.caption("Historical research · Fixed 218-stock universe · No automatic trading alerts")
    selected=st.selectbox("Company",stocks,format_func=label,key="research_choice")
    if selected not in explanations:
        st.info("No matching research record.")
        return
    row=explanations[selected]
    st.write(f"As of **{report['as_of']}**, the model estimated the chance of a {report['target'].lower()}.")
    a,b,c=st.columns(3)
    a.metric("Historical model estimate",f"{row['score']:.1%}")
    b.metric("Training reference at mean inputs",f"{1/(1+math.exp(-row['base_log_odds'])):.1%}")
    c.metric("Stocks compared",report["symbols"]-1)
    st.subheader("What influenced this estimate?")
    labels={"tracking60":"Volatility of returns relative to peers over 60 sessions",
            "return5":"Five-session return","return20":"Twenty-session return","relative20":"Twenty-session relative return",
            "volatility20":"Daily volatility over 20 sessions","downside40":"Downside variation","drawdown60":"Drawdown from 60-day high","correlation60":"Correlation with peers"}
    for name,value in sorted(row["contributions"].items(),key=lambda item:-abs(item[1])):
        st.write(f"**{labels[name]}** was {row['inputs'][name]:.2%}. Its contribution was {value:+.3f} in log-odds, which {'raised' if value>0 else 'lowered'} the estimate relative to the training reference.")
    st.caption("These are exact terms of the fitted logistic equation. A model association does not establish a cause. Peer returns are equally weighted and span multiple industries.")
    with st.expander("Evaluation and limitations",expanded=True):
        st.write(f"Tested {report['test_rows']:,} observations from {report['first']} to {report['last']}. Model selection used earlier years only.")
        results=pd.DataFrame(report["test"]).T
        results["validation_brier"]=pd.Series(report["validation"])
        st.dataframe(results.style.format({"brier":"{:.5f}","average_precision":"{:.2%}","alerts":"{:.0f}","hits":"{:.0f}","validation_brier":"{:.5f}"}),width="stretch")
        st.caption("Brier score measures probability error. Lower is better. Average precision measures ranking quality. Higher is better.")
        for interval in report.get("brier_gain", []):
            lo,hi=interval["percentile_95"]
            st.write(f"{interval['block_dates']}-session blocks · 95% bootstrap range for error reduction vs constant rate: {lo:+.5f} to {hi:+.5f}")
        st.caption("The longer blocks give a range that includes zero. The improvement could reflect which months we tested.")
        st.info("The relative volatility model won validation. It issued no alerts at 50% during this test. Overlapping windows and selection of surviving stocks limit reliability. The automotive study uses a different benchmark.")


def collection_page(directory,stocks):
    st.title("My saved lists")
    st.caption("Stored in the local SQLite database on this computer. Anyone with access to the local application can see these lists. Use sample holdings.")
    open_local(version())
    active=directory[(directory.Active=="True")&directory.Type.isin(["Company security","Alternate equity"])].set_index("ISIN")
    with closing(connect(DB)) as db:
        mode=st.radio("Collection",["Watchlists","Portfolios"],horizontal=True)
        table=mode.lower()
        saved={r["id"]:r for r in records(db,table)}
        key=st.selectbox("Open or create",[""]+list(saved),format_func=lambda k:saved[k]["name"] if k else "Create new",key="collection_"+table)
        selected=saved.get(key,{})
        prefix=table+"_"+key
        name=st.text_input("Name",value=selected.get("name",""),max_chars=80,key=prefix+"_name")
        ids=list(selected.get("ids",selected.get("holdings",{})))
        options=active.index.tolist()
        if set(ids)-set(options):
            st.warning("This saved list includes unavailable securities. Review it before removing any entries.")
        labels={k:f"{r.Company} · {r.NSE or r.BSE}" for k,r in zip(active.index,active.itertuples())}
        picked=st.multiselect("Choose stocks",options,default=[s for s in ids if s in labels],
                              format_func=labels.get,max_selections=100 if table=="portfolios" else 200,key=prefix+"_stocks")
        amounts={}
        if table=="portfolios":
            cols=st.columns(3)
            for i,s in enumerate(picked):
                amounts[s]=cols[i%3].number_input(labels[s],min_value=.01,max_value=1e10,
                    value=float(selected.get("holdings",{}).get(s,100000)),key=prefix+s)
        if st.button("Save changes" if key else "Save new",type="primary",disabled=not name.strip() or not picked):
            if table=="watchlists":
                save_list(db,name,picked,key or None)
            else:
                body=json.dumps(dict(name=name.strip(),holdings=amounts))
                with db:
                    if key:
                        db.execute("UPDATE portfolios SET body=? WHERE id=?",(body,key))
                    else:
                        db.execute("INSERT INTO portfolios VALUES (?,?)",(uuid4().hex,body))
            st.session_state["saved_message"]="Saved locally. Choose the list above to reopen it."
            st.rerun()
        if "saved_message" in st.session_state:
            st.success(st.session_state.pop("saved_message"))
        if picked:
            combined=pd.concat([market("NSE"),market("BSE")]).drop_duplicates("ISIN").set_index("ISIN")
            view=active.loc[picked,["Company","Sector","LastTrade"]].join(combined[["close","change_1"]])
            st.dataframe(view.style.format({"close":"₹{:,.2f}","change_1":"{:.2%}"},na_rep="—"),width="stretch")
            st.caption("Latest session only. NSE is preferred when both venues have a trade.")
            symbols=active.loc[picked,"NSE"].tolist()
            if amounts and all(s in stocks for s in symbols):
                def use_portfolio():
                    st.session_state["scenario_holdings"]=symbols
                    for isin,symbol in zip(picked,symbols):
                        st.session_state["amount_"+symbol]=int(round(amounts[isin]))
                    st.session_state["page"]="Portfolio test"
                st.button("Open in portfolio test",on_click=use_portfolio,disabled=any(v<1 or v>1e8 for v in amounts.values()))
            elif amounts:
                st.caption("The historical simulator requires adjusted prices for every holding.")
        if key:
            with st.expander("Remove this saved list"):
                yes=st.checkbox("I understand this removes the saved list",key=prefix+"_confirm")
                if st.button("Delete permanently",disabled=not yes):
                    with db:
                        db.execute(f"DELETE FROM {table} WHERE id=?",(key,))
                    st.rerun()


def analytics_page(prices,stocks,label):
    st.title("Portfolio comparison")
    st.caption("Compare your allocation with equal weights and a minimum-variance allocation. The 2025 comparison uses only earlier data for fitting.")
    selected=st.multiselect("Choose 2–100 stocks",stocks,default=st.session_state.get("scenario_holdings",["TCS","ITC","MARUTI","SBIN","RELIANCE"])[:100],
                            format_func=label,max_selections=100,key="allocation_symbols")
    if len(selected)<2:
        st.info("Choose at least two stocks.")
        return
    with st.expander("Adjust invested amounts in INR"):
        cols=st.columns(3)
        amounts={s:cols[i%3].number_input(s,1,100000000,max(1,int(st.session_state.get("amount_"+s,100000))),key="allocation_"+s) for i,s in enumerate(selected)}
    cap=st.slider("Maximum weight per stock in the fitted allocation",math.ceil(100/len(selected)),100, max(35,math.ceil(100/len(selected))),format="%d%%")
    report=analyze(prices,amounts,cap/100)
    results=report["comparison"]
    metrics=pd.DataFrame({name:r["evaluation"] for name,r in results.items()}).T
    metrics.index=["Entered","Equal weights","Minimum variance"]
    metrics.columns=["Return","Annual volatility","Max drawdown","Worst day"]
    st.subheader("2025 outcomes")
    st.dataframe(metrics.style.format("{:.2%}"),width="stretch")
    st.caption(f"Matching the fitted weights would move {report['turnover']:.1%} of capital. {report['note']}")
    weights=pd.DataFrame({name:r["weights"] for name,r in results.items()})
    weights.columns=metrics.index
    st.subheader("Starting allocations")
    st.bar_chart(weights,stack=False)
    st.dataframe(weights.style.format("{:.2%}"),width="stretch")
    st.subheader("Strongest correlations in 2019–2024")
    st.dataframe(pd.DataFrame(report["strongest_pairs"]).style.format({"correlation":"{:.3f}"}),hide_index=True,width="stretch")
    x,y=st.columns(2)
    x.download_button("Download PDF comparison",portfolio_pdf(report),"portfolio_comparison.pdf","application/pdf")
    y.download_button("Download weights CSV",weights.to_csv(index_label="Symbol"),"weights.csv","text/csv")
