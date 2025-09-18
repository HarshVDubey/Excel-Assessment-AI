# app.py
import streamlit as st
import json
import pandas as pd
from evaluator import evaluate
from prompts import INTRO_PROMPT
from report_generator import generate_summary, export_pdf

# Compatibility shim for rerun (works across Streamlit versions)
if hasattr(st, "rerun"):
    rerun = st.rerun
else:
    rerun = st.experimental_rerun

st.set_page_config(page_title="AI Excel Mock Interviewer (Gemini PoC)", layout="centered")
st.title("AI-Powered Excel Mock Interviewer — PoC (Gemini-ready)")
st.caption("Prototype: deterministic checks + Gemini evaluation (if GEMINI_API_KEY set).")

# Load questions
with open("questions.json", "r") as f:
    QUESTIONS = json.load(f)

if "state" not in st.session_state:
    st.session_state.state = {"q_index": 0, "transcript": [], "scores": []}

def start_new():
    st.session_state.state = {"q_index": 0, "transcript": [], "scores": []}
    rerun()

def end_interview():
    transcript = st.session_state.state["transcript"]
    candidate_name = st.text_input("Enter candidate name for report:", "Candidate")

    summary_md, avg = generate_summary(transcript, candidate_name)
    st.success(f"Interview finished. Average score: {avg:.1f}/100")

    # Show markdown summary
    st.markdown(summary_md)

    # Download options
    st.download_button(
        "Download Transcript (JSON)",
        json.dumps(st.session_state.state, indent=2),
        file_name="transcript.json"
    )

    if st.button("Download PDF Report"):
        path = export_pdf(transcript, filename="report.pdf", candidate_name=candidate_name)
        with open(path, "rb") as f:
            st.download_button("Click to download PDF", f, file_name="report.pdf")

st.sidebar.header("Controls")
if st.sidebar.button("Start New Interview"):
    start_new()

q_index = st.session_state.state["q_index"]
if q_index >= len(QUESTIONS):
    end_interview()
    st.stop()

question = QUESTIONS[q_index]
st.markdown(f"### Question {q_index+1}: {question['title']}")
st.write(question['text'])

# Show sample input
sample_vals = question.get("sample_values", {})
if sample_vals:
    st.info("Sample input (for deterministic checks)")
    if "Regions" in sample_vals and "Sales" in sample_vals:
        df = pd.DataFrame({"Region": sample_vals["Regions"], "Sales": sample_vals["Sales"]})
        st.dataframe(df)
    else:
        for k, v in sample_vals.items():
            st.write(f"**{k}**: {v}")

answer = st.text_area("Your answer (paste formula or explain)", height=140, key=f"answer_{q_index}")

cols = st.columns(2)
with cols[0]:
    if st.button("Submit Answer"):
        if not answer.strip():
            st.warning("Please enter an answer before submitting.")
        else:
            with st.spinner("Evaluating..."):
                eval_result = evaluate(question, answer)
            entry = {"question": question, "answer": answer, "eval": eval_result}
            st.session_state.state["transcript"].append(entry)
            st.session_state.state["scores"].append({"total": eval_result.get("total", 0)})
            st.session_state.state["q_index"] += 1
            rerun()

with cols[1]:
    if st.button("Skip Question"):
        st.session_state.state["transcript"].append(
            {"question": question, "answer": "[SKIPPED]", "eval": {"verdict": "Skipped", "total": 0, "feedback": "Candidate skipped."}}
        )
        st.session_state.state["q_index"] += 1
        rerun()

st.markdown("---")
st.markdown("#### Previous responses")
for i, t in enumerate(st.session_state.state["transcript"]):
    st.markdown(f"**Q{i+1} - {t['question']['title']}**")
    st.write(t['answer'])
    st.write(f"Verdict: {t['eval'].get('verdict')} — Total: {t['eval'].get('total')}")
    st.write(f"Feedback: {t['eval'].get('feedback')}")
    if t['eval'].get('computed_output'):
        st.write(f"Deterministic check: {t['eval']['computed_output']}")
