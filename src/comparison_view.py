def comparison_view(st, report):
    import pandas as pd
    names={"constant":"Constant rate","logistic":"Original logistic","extended":"Expanded logistic",
           "boosted":"Gradient boosting","ensemble":"Equal blend","calibrated":"Calibrated blend"}
    st.subheader("Model comparison · 2022–2026")
    st.caption(f"Exploratory study · {report['rows']:,} observations across {report['dates']:,} dates · 10 stocks. Each year uses earlier training outcomes only.")
    frame=pd.DataFrame(report["pooled"]).T
    frame["mean_brier"]=pd.Series(report["mean_brier"])
    frame=frame.sort_values("mean_brier").rename(index=names)
    display=frame[["mean_brier","average_precision","top_two_precision","alerts","hits"]].copy()
    display.columns=["Mean annual Brier","Average precision","Top two precision","Alerts","Hits"]
    st.dataframe(display.style.format({"Mean annual Brier":"{:.5f}","Average precision":"{:.2%}",
        "Top two precision":"{:.2%}","Alerts":"{:.0f}","Hits":"{:.0f}"},na_rep="—"),width="stretch")
    st.caption("Lower Brier is better. Ranking metrics pool all dates. Top two precision counts underperformers among the two highest scores each day. Alerts use a separate 50% threshold.")
    lo,hi=report["deltas"]["extended"]
    st.info(f"The expanded model had the lowest mean error. Its pooled Brier difference versus the original has an approximate 95% interval of {lo:+.5f} to {hi:+.5f}. This includes zero. Automatic alerts remain disabled.")
    with st.expander("Compare results year by year"):
        metric=st.selectbox("Measure",["brier","average_precision"],format_func=lambda k:k.replace("_"," ").title())
        table=pd.DataFrame({year:{names[k]:v[metric] for k,v in scores.items()} for year,scores in report["annual"].items()}).T
        st.line_chart(table)
        st.dataframe(table.style.format("{:.4f}"),width="stretch")
        st.caption("Historical data has been reviewed before. This comparison cannot establish future performance. The calibrated blend learns only from earlier out-of-sample scores.")
