import json
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src.data_collection import ROOT, SYMBOLS
from src.knowledge_graph import build_graph
from src.study_data import STUDY, validate
from src.simulation import scenario, simulate, compare_paths

st.set_page_config(page_title="RippleRisk AI", layout="wide")
teal, coral, navy = "#007767", "#C24A29", "#244565"


def chart(fig, height=290):
    fig.update_layout(height=height, margin=dict(l=8, r=12, t=12, b=8),
                      hovermode="x unified", legend=dict(orientation="h", y=-0.22),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, width="stretch", theme=None,
                    config={"displayModeBar": False})


def money(n):
    digits = str(round(abs(n)))
    parts = [digits[-3:]]
    digits = digits[:-3]
    while digits:
        parts.insert(0, digits[-2:])
        digits = digits[:-2]
    return "₹" + ",".join(parts)


from src.workspace import price_panel, screen_page, research_page, analytics_page, filings_page, collection_page
from src.storage import version
from src.explorer import directory_page, load_directory
from src.auto_refresh import check
check()
directory=load_directory((ROOT/'data/directory.csv').stat().st_mtime_ns)
try:
    study=pd.read_csv(STUDY,index_col="Date",parse_dates=True)
    validate(study)
    graph=build_graph()
    prices=price_panel(version())
    if not prices.index.equals(study.index) or not np.isfinite(prices).all().all() or (prices<=0).any().any():
        raise ValueError("Invalid adjusted sample")
    extra=prices.drop(columns=SYMBOLS)
    prices=pd.concat([prices,study[["NIFTY_AUTO"]]],axis=1).copy()
except (OSError,ValueError,KeyError) as exc:
    st.error(f"Check market files. {exc}")
    st.stop()
stocks = SYMBOLS + list(extra.columns)
graph.add_nodes_from(stocks)
names = dict(zip(SYMBOLS, ["Maruti Suzuki","Mahindra & Mahindra","Bajaj Auto","Hero MotoCorp","Eicher Motors","TVS Motor","Bosch","Samvardhana Motherson","Bharat Forge","Apollo Tyres"]))
names.update(ASHOKLEY="Ashok Leyland", BALKRISIND="Balkrishna Industries", CEATLTD="CEAT",
             CUMMINSIND="Cummins India", ENDURANCE="Endurance Technologies", ESCORTS="Escorts Kubota",
             EXIDEIND="Exide Industries", GABRIEL="Gabriel India", JKTYRE="JK Tyre", LUMAXIND="Lumax Industries",
             MRF="MRF", SCHAEFFLER="Schaeffler India", SKFINDIA="SKF India", SUNDRMFAST="Sundram Fasteners",
             SUPRAJIT="Suprajit Engineering", TIINDIA="Tube Investments", UNOMINDA="Uno Minda", VGUARD="V-Guard Industries")


for row in directory.itertuples():
    if row.NSE in stocks and "Trading list" in row.NSE_status:
        names.setdefault(row.NSE,row.Company)

def stock_label(ticker):
    return f"{names.get(ticker,ticker)} · {ticker}"


st.html("""
<style>
header[data-testid=stHeader]{display:none}
.stMainBlockContainer{max-width:1190px;padding:1.35rem 4% 4rem}
.stApp{background:#f4f6fa;color:#142540}
.brand,.result,.entry{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.brand{font-size:22px;font-weight:800;letter-spacing:-.7px}
.brand i{display:inline-block;background:#216153;color:white;padding:4px 11px;border-radius:11px;font-style:normal;margin-right:9px}
.brand span{font-size:13px;color:#526577;letter-spacing:0;font-weight:500}
.result{background:radial-gradient(ellipse at top right,#255b62,transparent 68%),#10283e;border-radius:20px;padding:26px 30px;color:white}
.result small{color:#bfdbdc;font-size:14px}
.result strong{display:block;font-size:clamp(26px,3vw,38px);letter-spacing:-1px}
.result .loss{color:#ffb99c}
.entry{font-size:15px;font-weight:600;margin:15px 0 7px}
.track{height:8px;background:#ecf0f5;border-radius:8px;overflow:hidden}
.track div{height:100%;background:#e27552;border-radius:8px}
[data-testid=stVerticalBlockBorderWrapper],.st-key-controls,.st-key-outlook,.st-key-affected{background:white;border-radius:16px}
h1{font-size:clamp(25px,3vw,34px)!important;letter-spacing:-1px;padding-bottom:0!important}
h3{font-size:19px!important;letter-spacing:-.4px}
button[role=tab] p{font-weight:600!important}
@media(max-width:680px){.result{padding:20px}.result>div{width:100%}.stMainBlockContainer{padding:1rem}}
.market{background:radial-gradient(circle at 93% 5%,#20675f,transparent 39%),linear-gradient(120deg,#11223e,#123c4c);padding:27px 32px;color:white;border-radius:21px;position:relative;overflow:hidden}
.market:after{content:"";position:absolute;right:-4%;top:-140px;width:38%;aspect-ratio:1;border-radius:50%;background:repeating-radial-gradient(circle,transparent 0 13px,#9ae4d72b 14px 15px);pointer-events:none}
.eyebrow{font-size:11px;font-weight:700;letter-spacing:2px;color:#84e4cf}
.headline{font-size:clamp(25px,3vw,37px);font-weight:750;letter-spacing:-1.3px;margin:6px 0}
.intro{color:#d5e6ed;font-size:15px}
.facts{display:flex;gap:12px 38px;flex-wrap:wrap;margin-top:22px;color:#cee0e7;font-size:14px}
.facts strong{font-size:21px;color:#fff;margin-right:4px}
.market>*{position:relative;z-index:1}
.quick{background:#e7f5ef;border-radius:14px;padding:14px 22px;color:#154e43;font-size:14px}
.quick b{display:block;font-size:26px;letter-spacing:-.5px}
.st-key-directory{background:white;border-radius:18px;padding:8px}
.st-key-page button{border-radius:9px!important;font-weight:600}
@media(max-width:650px){.market{padding:20px}.market:after{display:none}.facts{gap:6px}.facts div{width:100%}.st-key-directory{padding:0}}
</style>""")
st.html('<div class="brand"><div><i>◎</i>RippleRisk AI</div><span>India &nbsp; / &nbsp; Research workspace</span></div>')
# Keep inputs when Streamlit clears widgets on another page.
for key in list(st.session_state):
    if key.startswith(("amount_","scenario_","market_","allocation_")):
        st.session_state[key]=st.session_state[key]
page=st.pills("Navigation",["Stock directory","Screener","Announcements","Saved lists","Portfolio test","Compare weights","Price history","Supplier map","Stock research","Model results"],default="Stock directory",key="page",label_visibility="collapsed")
pages={"Screener":screen_page,"Announcements":filings_page,
       "Saved lists":lambda:collection_page(directory,stocks),
       "Compare weights":lambda:analytics_page(prices,stocks,stock_label),
       "Stock research":lambda:research_page(stocks,stock_label)}
if page in pages:
    pages[page]()
    st.stop()
if not page or page=="Stock directory":
    directory_page(directory,stocks,money)
    st.stop()
if page=="Supplier map":
    view=st.radio("Relationship source",["Company disclosures","Hypothetical scenario"],horizontal=True)
    if view=="Company disclosures":
        from src.supplier_view import render_disclosures
        render_disclosures(directory)
        st.stop()
if page in ("Portfolio test","Supplier map"):
    st.title("What happens to my portfolio?" if page=="Portfolio test" else "How are these companies connected?")
    st.caption("Choose a company and move the slider. See how much your portfolio could lose under these assumptions.")
    with st.container(border=True,key="controls"):
        a,b,c = st.columns([1.4,1,1])
        source = a.selectbox("Company", stocks, format_func=stock_label,key="scenario_stock")
        linked = graph.out_degree(source)>0
        cut = b.slider("Production cut" if linked else "Share price drop",0,100,40 if linked else 10,5,format="%d%%",key="scenario_cut_"+str(linked))
        days = c.selectbox("Time horizon",[5,10,20,40,60],index=2,key="scenario_days",format_func=lambda x:f"{x} trading days")
        with st.expander(f"Edit portfolio · choose from {len(stocks)} stocks"):
            selected = st.multiselect("Search by company or ticker", stocks, default=SYMBOLS,key="scenario_holdings",format_func=stock_label)
            st.caption("Each selected stock starts at ₹1,00,000. Change the amounts below.")
            cols = st.columns(3)
            amounts = {n:cols[i%3].number_input(names.get(n,n),0,100000000,100000,10000,key="amount_"+n) for i,n in enumerate(selected)}
            holdings = pd.Series(amounts,dtype=float).reindex(stocks,fill_value=0)
        sensitivity=100
        if linked:
            with st.expander("Adjust price assumptions"):
                sensitivity = st.slider("Assumed share price drop if production stops completely",0,100,25,5,format="%d%%",key="scenario_sensitivity")
                st.write(f"A {cut}% production cut implies a {cut*sensitivity/100:g}% share price drop in this example. Suppliers are scaled by their assumed sales shares.")
    if holdings.sum()==0:
        st.warning("Select a stock and enter an amount above zero in Edit portfolio.")
        st.stop()
    detail = scenario(graph,source,cut/100,sensitivity/100)
    held = holdings[holdings>0]
    if source not in held.index and not linked:
        st.info(f"{names[source]} is outside your portfolio. Add it in Edit portfolio to see a direct loss.")
    base,stress = simulate(prices[held.index],held,detail.Haircut,days)
    total = holdings.sum()
    detail["Holding (INR)"] = holdings
    detail["Initial drop (INR)"] = holdings*detail.Haircut
    terminal = stress[:,-1]
    low = np.quantile(terminal,.05)
    drop = detail["Initial drop (INR)"].sum()
    losses = detail["Initial drop (INR)"].sort_values(ascending=False)
    losses = losses[losses>0]
    if page=="Portfolio test":
        st.html(f"""<div class="result"><div><small>Starting value · {len(held)} stocks</small><strong>{money(total)}</strong></div>
    <div><small>Immediate loss · {drop/total:.2%}</small><strong class="loss">{money(drop)}</strong></div>
    <div><small>Value after the cut</small><strong>{money(total-drop)}</strong></div></div>""")
        note = "Supplier links are hypothetical." if graph.out_degree(source) else "No suppliers are mapped for this company. Only direct effects are included."
        st.caption(f"{names[source]} shares are assumed to fall {cut*sensitivity/100:g}%. {note}")
        left,right = st.columns([1.55,1])
        with left.container(border=True,key="outlook"):
            st.subheader(f"Possible outcomes after {days} days")
            st.caption(f"Half the simulated portfolios finish above {money(np.median(terminal))}. The shaded area covers the middle 90% of outcomes.")
            fig = go.Figure()
            x = list(range(days+1))
            for q in (.95, .05):
                fig.add_scatter(x=x, y=np.quantile(stress,q,axis=0), line=dict(width=0),
                                name=f"Stress P{int(q*100)}", showlegend=q==.05,
                                fill="tonexty" if q==.05 else None, fillcolor="rgba(0,119,103,.13)",
                                hovertemplate="₹%{y:,.0f}")
            fig.data[1].name = "Middle 90%"
            for a, label, color, dash in [(base,"Without cut",navy,"dot"),(stress,"With cut",teal,"solid")]:
                fig.add_scatter(x=x, y=np.median(a,axis=0), name=label,
                                line=dict(color=color,width=3,dash=dash), hovertemplate="₹%{y:,.0f}")
            fig.update_xaxes(title="Trading days")
            chart(fig)
        with right.container(border=True,key="affected"):
            st.subheader("Where the loss comes from")
            if losses.empty:
                st.info("No immediate loss. The current cut, price response or affected holdings are zero.")
            for ticker,amount in losses.items():
                st.html(f'<div class="entry"><span>{names[ticker]}</span>{money(amount)}</div><div class="track"><div style="width:{amount/drop*100}%"></div></div>')
                st.caption("Direct impact" if ticker==source else f"Supplier · assumes {graph[source][ticker]['share']:.0%} of sales depend on {names[source]}")
            st.divider()
            st.caption(f"In 5% of simulations the ending value is at or below {money(low)}.")
        st.subheader("How much downside did the simulation show?")
        summary=compare_paths(base,stress)
        risk=pd.DataFrame(summary).T
        risk.index=["Without shock","With shock"]
        risk.columns=["Ended below start","95th percentile loss","Mean loss in worst 5%","Median peak-to-trough fall"]
        st.dataframe(risk.style.format({"Ended below start":"{:.1%}","95th percentile loss":"₹{:,.0f}",
            "Mean loss in worst 5%":"₹{:,.0f}","Median peak-to-trough fall":"{:.1%}"}),width="stretch")
        st.caption("Losses use your original investment, including any immediate shock. A negative loss is a gain. Frequencies describe the simulated paths only.")
        with st.expander("How to read this simulation"):
            st.write("Day 0 applies one assumed price drop equal to exposure times the price response. Both portfolios then follow identical random five-session blocks of historical returns across all stocks, sampled with replacement (seed 42). Holdings are never rebalanced. No fees or taxes. The band shows simulated percentiles at each session. Historical patterns may change. No ML score enters the simulation.")
        export = detail.loc[held.index].assign(shock_type="Production cut" if linked else "Price drop",source=source, cut_pct=cut, response_pct=sensitivity, sessions=days,
                               terminal_median=np.median(terminal), terminal_p05=low, hypothetical=True)
        st.download_button("Download scenario CSV", export.to_csv(index_label="Stock").encode("utf-8-sig"),
                           "hypothetical_scenario.csv", "text/csv")
if page=="Supplier map":
    st.subheader("Customer → supplier · 10 companies")
    st.caption("All eight links are fictional. Width shows the assumed share of each supplier’s sales. Shares across suppliers do not add up to a customer total.")
    edges = list(graph.edges(data=True))
    fig = go.Figure(go.Sankey(
        node=dict(label=[names[n] for n in SYMBOLS], pad=22, thickness=14,
                  color=[coral if n==source else teal if detail.loc[n,"Exposure"] else navy for n in SYMBOLS]),
        link=dict(source=[SYMBOLS.index(u) for u,v,d in edges],
                  target=[SYMBOLS.index(v) for u,v,d in edges],
                  value=[100*d["share"] for u,v,d in edges],
                  color=["rgba(194,74,41,.45)" if u==source else "rgba(36,69,101,.13)" for u,v,d in edges],
                  hovertemplate="%{source.label} → %{target.label}: %{value}%<extra></extra>")))
    chart(fig, 385)
    st.caption("Exposure follows the strongest path. Multiply the cut by each sales share along that path. Haircut is the assumed fractional price drop.")
    st.dataframe(detail.loc[SYMBOLS].sort_values("Exposure",ascending=False).style.format(
        {"Exposure":"{:.1%}", "Haircut":"{:.1%}", "Holding (INR)":"{:,.0f}", "Initial drop (INR)":"{:,.0f}"}))
if page=="Price history":
    stock = st.selectbox("Search stocks with historical prices", stocks, format_func=stock_label,key="compare")
    pair = prices[[stock,"NIFTY_AUTO"] if stock in SYMBOLS else [stock]].dropna()
    st.subheader("Growth of ₹100")
    st.caption(f"Yahoo Finance adjusted closes · {pair.index[0]:%d %b %Y} to {pair.index[-1]:%d %b %Y} · shared dates only. Dividend treatment may differ.")
    fig = go.Figure()
    for name, color in zip(pair.columns,[teal,navy]):
        fig.add_scatter(x=pair.index, y=100*pair[name]/pair[name].iloc[0], name=name,
                        line=dict(color=color), hovertemplate="₹%{y:.2f}")
    chart(fig,410)
if page=="Model results":
    from src.comparison_view import comparison_view
    comparison_view(st,json.loads((ROOT/"models/ensemble.json").read_text()))
    st.divider()
    st.subheader("Earlier 2026 evaluation")
    study=json.loads((ROOT/"models/research_2026.json").read_text())
    st.write(f"2026 · {study['rows']:,} stock observations on {study['dates']} dates. Last measured outcome on {study['last_outcome']}.")
    st.caption("Target: trailing Nifty Auto by more than five percentage points over the next 20 sessions. Smaller Brier scores indicate smaller probability errors. Higher average precision indicates better ranking.")
    frame=pd.DataFrame(study["holdout"]).T
    frame.insert(0,"Validation Brier",pd.Series(study["mean_brier"]))
    frame.index=["Constant rate","Original logistic","Relative volatility","Multiple horizons"]
    frame.columns=["Validation Brier","2026 Brier","Average precision","Alerts","Hits"]
    st.dataframe(frame.style.format(
        {"Validation Brier":"{:.5f}","2026 Brier":"{:.5f}","Average precision":"{:.2%}","Alerts":"{:.0f}","Hits":"{:.0f}"}),width="stretch")
    st.info("Relative volatility won 2021–25 validation. The original logistic model had the lowest error in 2026. Neither issued an alert at 50%. These experiments do not justify automatic alerts.")
    st.caption("A 20-date block bootstrap interval for the error difference includes zero. Adjacent observations overlap.")
    st.subheader("2025 historical evaluation · original 10 stocks")
    report = json.loads((ROOT/"models/walk_forward.json").read_text())
    results = report["holdout_2025"]
    st.write(f"{results['positives']} of {results['test_rows']:,} observations trailed Nifty Auto by more than five percentage points over 20 sessions.")
    table = pd.DataFrame({label: results[k] for k,label in [
        ("constant","Constant rate"), ("logistic","Logistic regression"), ("forest","Random forest")]}).T
    st.dataframe(table[["brier","average_precision","alerts","hits"]].style.format(
        {"brier":"{:.5f}","average_precision":"{:.2%}","alerts":"{:.0f}","hits":"{:.0f}"}))
    st.info("Logistic regression had the lowest average probability error in 2021–2024 validation. It issued zero alerts at 50% in 2025. The forest issued one false alert. These results do not establish reliable forecasting or contagion.")
    st.caption("Lower Brier score and higher average precision are better. Overlapping windows are dependent. This evaluation uses historical prices only.")


