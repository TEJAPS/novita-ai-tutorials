"""Local-only demo UI for the synthetic CSV data analyst."""
import csv
import hashlib
import io

import pandas as pd
import streamlit as st

from src.agent import analyze
from src.config import MAX_CSV_BYTES, SAMPLE_CSV

st.set_page_config(page_title="Novita Sandbox Data Analyst", layout="wide")
st.title("Novita Sandbox Data Analyst")
st.caption("Generate Python with a Novita LLM and execute it in a short-lived cloud sandbox.")
uploaded = st.file_uploader("Optional synthetic CSV (UTF-8, up to 100 KB)", type=["csv"])
data = uploaded.getvalue() if uploaded else SAMPLE_CSV.read_bytes()
if not data or len(data) > MAX_CSV_BYTES:
    st.error("The CSV must be nonempty and under 100 KB.")
    st.stop()
try:
    preview = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
    if not preview:
        raise ValueError("No rows.")
    st.dataframe(pd.DataFrame(preview[:10]), hide_index=True)
except (ValueError, csv.Error):
    st.error("Please choose a valid UTF-8 CSV.")
    st.stop()
question = st.text_area("Question", "Calculate total revenue and revenue by product. Include a chart.", max_chars=2000)
consent = st.checkbox("I confirm this is synthetic data and understand it will be sent to Novita; execution may use credits.")
input_signature = (hashlib.sha256(data).hexdigest(), question)
if st.button("Analyze", disabled=not consent or not question.strip(), type="primary"):
    with st.spinner("Running the agent and sandbox..."):
        try:
            result = analyze(data, question)
            st.session_state["analysis"] = (input_signature, result)
        except Exception as exc:
            st.session_state.pop("analysis", None)
            st.error(f"Analysis failed ({type(exc).__name__}). Check terminal configuration and account access.")
if "analysis" in st.session_state:
    saved_signature, result = st.session_state["analysis"]
    if saved_signature != input_signature:
        st.info("Inputs have changed. Run the analysis again.")
        st.stop()
    st.subheader("Answer")
    st.text(result.answer)
    if result.chart:
        st.bar_chart(pd.DataFrame(result.chart).set_index("label")["value"])
    st.subheader("Execution trace")
    for i, trace in enumerate(result.traces, 1):
        with st.expander(f"Tool call {i} — exit {trace['exit_code']}"):
            st.code(trace["code"], language="python")
            st.text(trace["stdout"])
            if trace["stderr"]:
                st.text(trace["stderr"])
