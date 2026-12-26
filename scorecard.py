"""Offline snapshot of aggregate public results, plus optional local reruns."""
import json
from pathlib import Path
import streamlit as st

RUN = "https://github.com/Saksham06/applied-ai-lab/actions/runs/51906655740"
REFERENCE = {
    "retrieval": {"questions": 100, "metrics": {
        "bm25": {"recall5": .7158, "all_evidence5": .56, "mrr5": .6268},
        "dense": {"recall5": .7967, "all_evidence5": .68, "mrr5": .7778},
        "rrf": {"recall5": .8092, "all_evidence5": .67, "mrr5": .7712},
        "cross_encoder": {"recall5": .7808, "all_evidence5": .64, "mrr5": .729}}},
    "retail": {"recommendations": {"held_out_baskets": 3926,
                "hit_rate_at_10": {"popularity": .3668, "co_purchase": .5779}},
               "forecast": {"days": 56, "weekly_lag": {"wape": .2504},
                            "weekday_mean": {"wape": .2278}}},
    "ads": {"ad_rows": 1143, "approval_rows_without_clicks": 71,
            "ctr": {"916": .000234, "936": .000244, "1178": .000176},
            "cost per approval": {"916": 6.237917, "936": 15.810765, "1178": 63.832741}},
    "credit": {"records": 30000, "bands": {
        "status <= 0": {"count": 23182, "historical_rate": .1383, "wilson95": [.134, .1428]},
        "status 1": {"count": 3688, "historical_rate": .3395, "wilson95": [.3244, .3549]},
        "status >= 2": {"count": 3130, "historical_rate": .6955, "wilson95": [.6792, .7114]}}},
    "agents": {"model": "qwen2.5:0.5b", "questions": 12, "accepted": 7, "accepted_gold": 6, "top1_gold": 12}
}


def show():
    st.title("What changed on public data?")
    st.caption("REFERENCE RUN  ·  " + f"[Open source measurements]({RUN})")
    local = st.checkbox("Read my local reports instead")
    data = dict(REFERENCE)
    if local:
        try:
            data = {k: json.loads((Path("reports")/(k+".json")).read_text())["results"]
                    for k in REFERENCE}
        except (OSError, ValueError, KeyError):
            st.error("Generate all five reports using the README commands first.")
            return
    retrieval, agents = data["retrieval"], data["agents"]
    tabs = st.tabs(["Evidence retrieval", "Live agents", "Retail", "Advertising", "Credit audit"])
    with tabs[0]:
        metric = st.selectbox("Ranking metric", ["recall5", "all_evidence5", "mrr5"],
                              format_func={"recall5": "Mean evidence recall at five",
                                           "all_evidence5": "All evidence found at five",
                                           "mrr5": "Mean reciprocal rank at five"}.get)
        scores = retrieval["metrics"]
        best = max(scores, key=lambda key: scores[key][metric])
        st.metric(f"Best on {retrieval['questions']} questions · {best}", f"{scores[best][metric]:.4f}")
        st.bar_chart({"Method": list(scores), "Score": [v[metric] for v in scores.values()]},
                     x="Method", y="Score", color="#147D73", horizontal=True)
        st.caption("Each search is limited to its supplied FinQA filing. Change the metric to see how the winner changes.")
    with tabs[1]:
        st.subheader(agents["model"])
        for col, key in zip(st.columns(4), ["questions", "top1_gold", "accepted", "accepted_gold"]):
            col.metric(key.replace("_", " ").title(), agents.get(key, "n/a"))
        st.write("Top1 gold counts first-ranked matches before model review. Accepted gold counts citations that both passed review and matched a labeled source.")
        st.warning("A reviewer can accept an irrelevant source. Verify the filing before relying on an answer.")
        if "audit" in agents:
            st.dataframe(agents["audit"])
    with tabs[2]:
        rec = data["retail"]["recommendations"]
        forecast = data["retail"]["forecast"]
        left, right = st.columns(2)
        hit = rec["hit_rate_at_10"]
        left.metric("Co-purchase hit rate at ten", f"{hit['co_purchase']:.2%}",
                    f"{100*(hit['co_purchase']-hit['popularity']):+.2f} pp vs popularity")
        right.metric("Weekday mean WAPE", f"{forecast['weekday_mean']['wape']:.2%}",
                     f"{100*(forecast['weekday_mean']['wape']-forecast['weekly_lag']['wape']):+.2f} pp vs weekly lag",
                     delta_color="inverse")
        st.write(f"{rec['held_out_baskets']:,} multi-item baskets, {forecast['days']} holdout days. Sales are a proxy for demand.")
    with tabs[3]:
        a = data["ads"]
        st.dataframe([{"Campaign": k, "CTR": f"{v:.4%}",
                       "Cost per approval": a["cost per approval"][k]} for k, v in a["ctr"].items()])
        st.warning(f"{a['approval_rows_without_clicks']} of {a['ad_rows']} rows record approvals without clicks. Check attribution before changing spend.")
    with tabs[4]:
        st.write("Historical rates by recorded repayment code. Aggregate analysis only.")
        st.dataframe([{"Code": k, **v} for k, v in data["credit"]["bands"].items()])
