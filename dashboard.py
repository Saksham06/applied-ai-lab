"""Public benchmark results and a separate synthetic workshop."""
import streamlit as st
from agents import build
from lab import CASES
import analytics
import campaign
import retail
import forecast

st.set_page_config(page_title="Applied AI Lab", layout="wide")
st.caption("SAKSHAM SINGHAL   /   APPLIED AI LAB")
titles = {
    "campaign": "Why did app opens get more expensive?",
    "finance": "Why did cash flow fall as revenue grew?",
    "credit": "What drove a simulated score?",
    "retail": "Which backpack meets the revised brief?",
    "analytics": "Which network costs the most per open?",
    "forecast": "How much stock should we order tomorrow?"
}
case = st.sidebar.radio("Investigation", ["public benchmarks", *CASES], format_func=str.title)
if case == "public benchmarks":
    import scorecard
    scorecard.show()
    st.stop()
st.caption("SYNTHETIC SCENARIO")
st.title(titles[case])
state = build().invoke({"route": case})
result = state["result"]
st.caption("Workflow   /   " + " → ".join(state["trace"]))
if case == "campaign":
    incident = st.selectbox("Simulate conversion loss", ["network-b", "network-a", "network-c", "none"])
    result = campaign.report(campaign.generate(incident=incident))
    a, b = result["weeks"]
    for col, key in zip(st.columns(3), ["ctr", "open_rate", "cost_per_open"]):
        fmt = ".2f" if key == "cost_per_open" else ".2%"
        col.metric(key.replace("_", " ").title(), format(b[key], fmt),
                   format(b[key]-a[key], fmt), delta_color="inverse" if key == "cost_per_open" else "normal")
    st.write(result["next_check"])
    st.dataframe(result["flags"])
elif case == "finance":
    st.metric("Change in operating cash flow (INR millions)", result["cash_change"])
    st.bar_chart({"Driver": list(result["bridge"]), "Change": list(result["bridge"].values())},
                 x="Driver", y="Change")
    for item in result["evidence"]:
        st.write(" → ".join(item["path"]), item["quote"])
elif case == "retail":
    session = retail.Search()
    brief = st.text_input("First request", "work laptop backpack under 2000")
    follow = st.text_input("Refinement", "must be rainproof")
    for col, q in zip(st.columns(2), [brief, follow]):
        col.write(q)
        col.dataframe(session.turn(q))
elif case == "analytics":
    question = st.text_input("Business question", "show cost per open by network this week")
    try:
        result = analytics.ask(question)
        st.code(result["sql"], language="sql")
        st.dataframe(result["rows"])
    except ValueError as exc:
        st.warning(str(exc))
elif case == "forecast":
    st.metric("Suggested units if out of stock", result["order_if_no_stock"])
    st.line_chart({"Units": [r[2] for r in forecast.generate()]})
    st.write("Seasonal MAE", result["seasonal_mae"], "Adjusted MAE", result["adjusted_mae"])
else:
    st.info("Fictional records only. The coefficients are illustrative.")
    st.json(result)
with st.expander("Default scenario · execution record"):
    st.json(state)
