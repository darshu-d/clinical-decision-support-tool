"""Streamlit app for the TB screening decision tool.

Run:  streamlit run app.py
"""

import pandas as pd
import streamlit as st

from batch import generate_synthetic, plot_outcomes, run_batch, summarise
from flowchart import draw_flowchart
from tb_screening import CLASS_A, EXAM_ONLY, NO_FURTHER, TEST_NAMES, decide

st.set_page_config(page_title="TB Screening Decision Support", layout="wide")
st.title("TB Screening Decision Support")
st.caption("Teaching tool only. Not clinical advice.")

tab_patient, tab_batch, tab_chart = st.tabs(["Single patient", "Batch (CSV)", "Flowchart"])

OPTIONS = {"igra": ["positive", "negative"], "cxr": ["normal", "abnormal"],
           "sputum": ["negative", "positive"]}

with tab_patient:
    left, right = st.columns([1, 2])
    with left:
        st.subheader("1. Patient")
        age = st.number_input("Age (years)", 0.0, 120.0, 9.0, 1.0)
        hiv = st.checkbox("Known HIV infection")
        symptoms = st.checkbox("Signs or symptoms of TB")
        history = False
        if not (hiv or symptoms):
            history = st.checkbox("Personal history of TB")

        # Reveal each test only when the flowchart needs it
        answers = {}
        while True:
            r = decide(age, hiv or symptoms, history, **answers)
            if r.finished:
                break
            test = r.next_test
            st.subheader(f"{len(answers) + 2}. {TEST_NAMES[test]}")
            choice = st.radio(f"{TEST_NAMES[test]} result", ["not done yet"] + OPTIONS[test],
                              key=test, horizontal=True)
            if choice == "not done yet":
                break
            answers[test] = choice

    with right:
        if r.finished:
            colour = {CLASS_A: "error", NO_FURTHER: "success", EXAM_ONLY: "success"}[r.conclusion]
            getattr(st, colour)(f"**{r.conclusion}**")
        else:
            st.info(f"**Next step: {TEST_NAMES[r.next_test]}**. Enter the result on the left when it is back.")
        st.markdown(f"**Path:** {r.path}")
        st.markdown("\n".join(f"- {s}" for s in r.steps))
        st.pyplot(draw_flowchart(r.nodes, r.edges), use_container_width=True)

with tab_batch:
    st.write("Upload a CSV with columns `age, hiv_or_symptoms, tb_history, igra, cxr, sputum` "
             "(leave a result empty if the test has not been done), or use the synthetic example.")
    up = st.file_uploader("CSV file", type="csv")
    df = pd.read_csv(up) if up else generate_synthetic()
    try:
        res = run_batch(df)
    except (KeyError, ValueError) as e:
        st.error(f"Could not process the file: {e}")
        st.stop()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Patients", len(res))
    c2.metric("Class A TB", int((res["conclusion"] == CLASS_A).sum()))
    c3.metric("No further testing", int(res["conclusion"].isin([NO_FURTHER, EXAM_ONLY]).sum()))
    c4.metric("Waiting for a result", int((res["conclusion"] == "Pending").sum()))
    st.dataframe(summarise(res), use_container_width=True)
    st.pyplot(plot_outcomes(res), use_container_width=True)
    st.dataframe(res, use_container_width=True, hide_index=True)
    st.download_button("Download results", res.to_csv(index=False), "tb_screening_results.csv")

with tab_chart:
    st.pyplot(draw_flowchart(title="TB screening flowchart (redrawn)"), use_container_width=True)
