# report_generator.py
from fpdf import FPDF
import datetime

def generate_summary(transcript, candidate_name="Candidate"):
    """Generate a structured text summary from transcript."""
    scores = [t["eval"].get("total",0) for t in transcript]
    avg = sum(scores)/len(scores) if scores else 0

    strengths, improvements = [], []
    for t in transcript:
        feedback = t["eval"].get("feedback","")
        if "correct" in feedback.lower():
            strengths.append(feedback)
        else:
            improvements.append(feedback)

    report = []
    report.append(f"### Mock Excel Interview Report for {candidate_name}")
    report.append(f"**Date:** {datetime.date.today()}")
    report.append(f"**Average Score:** {avg:.1f}/100")
    report.append("")

    report.append("#### Strengths")
    if strengths:
        for s in strengths:
            report.append(f"- {s}")
    else:
        report.append("- None identified")

    report.append("")
    report.append("#### Areas to Improve")
    if improvements:
        for i in improvements:
            report.append(f"- {i}")
    else:
        report.append("- None identified")

    report.append("")
    report.append("#### Question-wise Breakdown")
    for i,t in enumerate(transcript):
        q = t["question"]
        report.append(f"**Q{i+1}: {q['title']}**")
        report.append(f"- Answer: {t['answer']}")
        report.append(f"- Verdict: {t['eval'].get('verdict')}")
        report.append(f"- Score: {t['eval'].get('total')}")
        report.append(f"- Feedback: {t['eval'].get('feedback')}")
        report.append("")

    return "\n".join(report), avg

def export_pdf(transcript, filename="report.pdf", candidate_name="Candidate"):
    """Export transcript summary as a PDF."""
    summary, avg = generate_summary(transcript, candidate_name)

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    for line in summary.split("\n"):
        pdf.multi_cell(0, 10, line)
    pdf.output(filename)
    return filename
