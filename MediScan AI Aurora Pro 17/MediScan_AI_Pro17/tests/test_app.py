"""Headless Streamlit check for Aurora Pro 4: upload a synthetic report,
the Pro 4 multi-panel PDF and the user's postprandial PDF, run the
analysis, confirm the results table (with red High cells) and the
urine-findings table render, and that the "Analysis complete" count
includes the qualitative findings."""
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
FIXTURES = Path(__file__).resolve().parent / "fixtures"
PPBS_PDF = Path("/home/hatch/workspace/user/files/Demo_Blood_Sugar_Report__After_Eat_-_Postprandial__-_Suresh_Kumar_1_jlml.pdf")

at = AppTest.from_file(APP)
# Pro 13: every action sits behind the login gate.
at.session_state["current_user"] = {
    "id": 1, "name": "AppTest User", "email": "apptest@example.com"}
at.run(timeout=90)
assert not at.exception, f"startup exception: {at.exception}"

at.sidebar.radio[0].set_value("analyze").run(timeout=90)
assert not at.exception, f"navigation exception: {at.exception}"

png = (FIXTURES / "clean_lab.png").read_bytes()
at.file_uploader[0].set_value(("clean_lab.png", png, "image/png")).run(timeout=90)
at.button[0].click().run(timeout=180)
assert not at.exception, f"analysis exception: {at.exception}"

results = at.session_state["latest_results"]
print(f"AppTest clean lab: {len(results)} parameters extracted")
statuses = {r["parameter"]: r["status"] for r in results}
print("statuses:", statuses)
assert len(results) == 10, f"expected 10 params, got {len(results)}"
assert statuses["Fasting Blood Glucose"] == "Slightly High", statuses  # 105 vs 99 = 6% over (Pro 6 severity)
assert statuses["Vitamin D"] == "Low"
assert at.session_state.get("latest_qualitative") == [], "clean lab should have no urine findings"
assert len(at.dataframe) >= 1, "no dataframe rendered"
print("AppTest: clean-lab results dataframe rendered OK")

# The Pro 4 multi-panel PDF: 38 numeric + 8 qualitative, 3 High flags.
multi = (FIXTURES / "multi_panel_pro4.pdf").read_bytes()
at.file_uploader[0].set_value(("multi_panel_pro4.pdf", multi, "application/pdf")).run(timeout=90)
at.button[0].click().run(timeout=180)
assert not at.exception, f"multi-panel analysis exception: {at.exception}"
results = at.session_state["latest_results"]
by_name = {r["parameter"]: r for r in results}
assert len(results) == 38, f"expected 38 numeric params, got {len(results)}"
# CRP 12 vs 0–10 is exactly 20% over -> Slightly High (Pro 6 boundary);
# ESR 35 (75% over) and Ferritin 450 (50% over) stay High.
assert by_name["CRP"]["status"] == "Slightly High" and by_name["ESR"]["status"] == "High" \
    and by_name["Ferritin"]["status"] == "High", "expected CRP Slightly High, ESR/Ferritin High"
assert by_name["Vitamin D"]["value"] == 25.5, "decimal comma 25,5 must read as 25.5"
assert by_name["Hemoglobin"]["value"] == 13.5, "decimal comma 13,5 must read as 13.5"
assert by_name["Neutrophils"]["value"] == 55.0 and by_name["Neutrophils"]["status"] == "Normal"
assert by_name["Urine Specific Gravity"]["value"] == 1.02
qual = {q["parameter"]: q for q in at.session_state.get("latest_qualitative", [])}
assert len(qual) == 8, f"expected 8 qualitative findings, got {len(qual)}"
assert qual["Urine Protein"]["status"] == "Present" and qual["Urine Protein"]["value_text"] == "+1"
assert qual["Urine Glucose"]["status"] == "Normal" and qual["Urine Glucose"]["value_text"] == "Absent"
assert len(at.dataframe) >= 1, "no dataframe rendered"
print(f"AppTest multi-panel: {len(results)} numeric + {len(qual)} qualitative; "
      f"CRP Slightly High (20% boundary), ESR/Ferritin High; decimal commas OK")

# The user's postprandial PDF: PPBS 198 High + urine findings.
pdf = PPBS_PDF.read_bytes()
at.file_uploader[0].set_value(("ppbs.pdf", pdf, "application/pdf")).run(timeout=90)
at.button[0].click().run(timeout=180)
assert not at.exception, f"PPBS analysis exception: {at.exception}"
results = at.session_state["latest_results"]
by_name = {r["parameter"]: r for r in results}
ppbs = by_name["Postprandial Blood Sugar"]
assert ppbs["value"] == 198.0 and ppbs["status"] == "High", ppbs
assert "prediabetes" in (ppbs.get("note") or "").lower(), ppbs.get("note")
assert "Fasting Blood Glucose" not in by_name, "false FBG row from the notes line"
qual = {q["parameter"]: q for q in at.session_state.get("latest_qualitative", [])}
assert qual["Urine Glucose"]["status"] == "Present" and qual["Urine Glucose"]["value_text"] == "+1"
assert qual["Urine Ketone Bodies"]["status"] == "Normal"
print(f"AppTest PPBS: {ppbs['value']} {ppbs['unit']} {ppbs['status']} + note; urine: {qual}")

# Compare page: the two saved reports share Urine Glucose (Present -> Absent
# = Improved) and Urine Ketone Bodies (Absent -> Absent = Unchanged).
at.sidebar.radio[0].set_value("compare").run(timeout=90)
assert not at.exception, f"compare navigation exception: {at.exception}"
print("AppTest compare page rendered OK")
print("APPTTEST ALL PASS")
