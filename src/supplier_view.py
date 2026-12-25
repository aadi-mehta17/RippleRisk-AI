import pandas as pd
from .disclosed import trace_portfolio
import plotly.graph_objects as go
import streamlit as st
from .disclosed import disclosed_links, neighborhood


def render_disclosures(directory):
    names = dict(zip(directory.NSE,directory.Company))
    links = disclosed_links()
    symbols = sorted({r[k] for r in links for k in ("customer","supplier")})
    st.subheader("Who supplies whom?")
    st.caption("Historical disclosures across five business areas. Each arrow runs from customer to supplier. Links may have changed since publication.")
    segment=st.selectbox("Business area",["All areas"]+sorted({r["segment"] for r in links}))
    segment=None if segment=="All areas" else segment
    if segment:
        symbols=sorted({r[k] for r in links if r["segment"]==segment for k in ("customer","supplier")})
    a,b = st.columns([2,1])
    focus = a.selectbox("Focus company",[""]+symbols,format_func=lambda s:names[s] if s else "All companies")
    depth = b.selectbox("Supplier levels",[1,2],disabled=not focus)
    rows = neighborhood(focus or None,depth,segment)
    st.write(f"**{len(rows)} links** · {sum(r['share'] is not None for r in rows)} with reported revenue shares")
    if focus:
        render_trace(focus, depth, directory, names, segment)
        st.caption("Includes direct customers of the selected company and its downstream supplier paths.")
    # Keep the two roles separate so a supplier can also be a customer.
    buyers = sorted({r["customer"] for r in rows})
    sellers = sorted({r["supplier"] for r in rows})
    labels = buyers+sellers
    fig = go.Figure(go.Sankey(
        node=dict(label=labels,color=["#214560"]*len(buyers)+["#067965"]*len(sellers),pad=18),
        link=dict(source=[buyers.index(r["customer"]) for r in rows],
                  target=[len(buyers)+sellers.index(r["supplier"]) for r in rows],
                  value=[1]*len(rows),
                  color=["rgba(0,119,103,.42)" if r["share"] is not None else "rgba(45,83,123,.16)" for r in rows],
                  customdata=[r["period"]+" · "+(f"{r['share']:.0%} of supplier revenue" if r["share"] is not None else "Share unknown") for r in rows],
                  hovertemplate="%{source.label} → %{target.label}<br>%{customdata}<extra></extra>")))
    fig.update_layout(height=max(230,43*len(buyers)+60),margin=dict(t=10,b=10,l=10,r=10))
    st.plotly_chart(fig,width="stretch",config={"displayModeBar":False})
    st.caption("Each ribbon represents one link. Green indicates a disclosed share. Width does not measure exposure. A company can appear on both sides.")
    st.subheader("Evidence by reporting period")
    table=pd.DataFrame([{"Customer":names[r["customer"]],"Supplier":names[r["supplier"]],
                         "Area":r["segment"],"Period":r["period"],"Supplier revenue":f"{r['share']:.0%}" if r["share"] is not None else "Unknown",
                         "Relationship":r["relationship"],"Page":str(r["page"] or "Web"),"Source":r["url"]} for r in rows])
    st.dataframe(table,hide_index=True,width="stretch",column_config={"Source":st.column_config.LinkColumn(display_text="Source")})
    st.caption("Two-step paths stay in one business area. Dates may differ, so a path alone cannot establish propagation. Reported shares are historical revenue concentrations. They do not imply a stock price response. The portfolio simulator uses separate fictional assumptions.")


def render_trace(source, depth, directory, names, segment):
    with st.expander("Check portfolio connections",expanded=True):
        st.caption("Start with your Portfolio test holdings or edit this separate example. Amounts are current holding values in rupees.")
        choices=directory.loc[directory.NSE_status.str.contains("Trading list") & directory.NSE.ne(""),"NSE"].unique().tolist()
        default=st.session_state.get("scenario_holdings",["MARUTI","LUMAXIND","LUMAXTECH","BHEL","TCS"])
        picked=st.multiselect("Holdings to check",choices,default=[x for x in default if x in choices],
                              format_func=lambda x:f"{names[x]} · {x}",max_selections=100,key="trace_picks")
        cols=st.columns(3)
        amounts={s:cols[i%3].number_input(s,0,100000000,int(st.session_state.get("amount_"+s,100000)),
                                         1000,key="trace_"+s) for i,s in enumerate(picked)}
        amounts={s:v for s,v in amounts.items() if v}
        if not amounts:
            st.info("Add a positive holding to check connections.")
            return
        result=trace_portfolio(source,amounts,depth,segment)
        totals=result["totals"]
        a,b,c=st.columns(3)
        a.metric("Selected company",f"₹{totals['source']:,.0f}")
        b.metric("Linked suppliers",f"₹{result['linked_supplier_value']:,.0f}")
        c.metric("Outside the sample",f"₹{totals['outside_sample']:,.0f}")
        st.caption("These are holding values, not expected losses. Each holding counts once. Missing links do not establish safety.")
        table=[]
        for item in result["holdings"]:
            paths=[" → ".join([source]+[edge["supplier"] for edge in path]) for path in item["paths"]]
            table.append({"Holding":item["symbol"],"Value (INR)":item["value"],
                          "Connection":item["status"].replace("_"," ").title(),"Paths":"  |  ".join(paths) or "—"})
        st.dataframe(pd.DataFrame(table),hide_index=True,width="stretch")

        if result["shared_customers"]:
            st.markdown("**Customers shared by several holdings**")
            st.caption("Across your entire selection. The same holding can appear under several customers, so these values must not be added together.")
            st.dataframe(pd.DataFrame([{"Customer":names[r["customer"]],
                "Suppliers":", ".join(r["suppliers"]),"Combined holdings (INR)":r["holding_value"]}
                for r in result["shared_customers"]]),hide_index=True,width="stretch")
