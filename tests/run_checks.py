"""Regression + Pro 4 checks for MediScan AI Aurora Pro 4.

Usage:
    python tests/run_checks.py [project_dir]
Default project_dir is the parent of this tests/ folder.
Exit code 0 when every check passes.

Covers: OCR/parser regression (T1-T5), the postprandial PDF (T6),
parser edge cases (T7), reminders incl. AM/PM and .ics (T8), MediX
multilingual replies (T9), MediX voice auto-detect (T10), the 36 new
Pro 4 numeric tests + 6 new qualitative findings (T11), decimal-comma
reading (T12), qualitative findings inside the analyses (T13).
"""
import io
import sys
import tempfile
import wave
from pathlib import Path
from unittest import mock

PROJECT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(PROJECT))

from modules.analyzer import DUAL_RANGES, analyze_parameters, RANGES  # noqa: E402
from modules.document_reader import extract_text, extract_document  # noqa: E402
from modules.features import build_health_summary, compare_reports, consultation_prep  # noqa: E402
from modules.report_parser import (  # noqa: E402
    _parse_range,
    _to_float,
    extract_parameters,
    extract_qualitative_findings,
)
import modules.database as db  # noqa: E402
from modules.medix import medix_reply  # noqa: E402
from modules.voice import detect_script_lang, transcribe_audio_auto  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"
PPBS_PDF = Path("/home/hatch/workspace/user/files/Demo_Blood_Sugar_Report__After_Eat_-_Postprandial__-_Suresh_Kumar_1_jlml.pdf")

# (parameter, value, unit, reference range, expected status)
# Statuses are Pro 6 severity: FBG 105 is 6% over -> Slightly High;
# Total Cholesterol 230 is 15% over -> Slightly High; Creatinine 1.4
# is 8% over -> Slightly High; WBC 12.5 is 14% over -> Slightly High.
# LDL 145 (45% over) and Vitamin D 15 (25% below) stay High / Low.
ROWS = [
    ("Hemoglobin", "16.8", "g/dL", "12.0 - 17.5", "Normal"),
    ("Fasting Blood Glucose", "105", "mg/dL", "70 - 99", "Slightly High"),
    ("Random Blood Glucose", "130", "mg/dL", "70 - 140", "Normal"),
    ("Total Cholesterol", "230", "mg/dL", "0 - 200", "Slightly High"),
    ("HDL Cholesterol", "45", "mg/dL", "40 - 100", "Normal"),
    ("LDL Cholesterol", "145", "mg/dL", "0 - 100", "High"),
    ("Creatinine", "1.4", "mg/dL", "0.6 - 1.3", "Slightly High"),
    ("WBC Count", "12.5", "10^3/uL", "4.0 - 11.0", "Slightly High"),
    ("Platelet Count", "380", "10^3/uL", "150 - 450", "Normal"),
    ("Vitamin D", "15", "ng/mL", "20 - 100", "Low"),
]


def check_params(results, label):
    by_name = {r["parameter"]: r for r in results}
    missing, wrong = [], []
    for name, value, _unit, _ref, status in ROWS:
        got = by_name.get(name)
        if got is None:
            missing.append(name)
        else:
            if abs(got["value"] - float(value)) > 0.05:
                wrong.append(f"{name}: got {got['value']} want {value}")
            elif got["status"] != status:
                wrong.append(f"{name}: status {got['status']} want {status}")
    ok = not missing and not wrong
    print(f"[{'PASS' if ok else 'FAIL'}] {label}: "
          f"{len(by_name)}/{len(ROWS)} found"
          + (f" | missing: {', '.join(missing)}" if missing else "")
          + (f" | wrong: {'; '.join(wrong)}" if wrong else ""))
    return ok


def silence_wav(seconds=1):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 16000 * seconds)
    return buf.getvalue()


def main():
    all_ok = True

    # ---- T1: clean scanned image, all 10 parameters ----
    text = extract_text((FIXTURES / "clean_lab.png").read_bytes(), "clean_lab.png")
    results = analyze_parameters(extract_parameters(text))
    all_ok &= check_params(results, "T1 clean image (10 params)")

    # ---- T2: mixed PDF - embedded header + scanned table image ----
    text = extract_text((FIXTURES / "mixed.pdf").read_bytes(), "mixed.pdf")
    results = analyze_parameters(extract_parameters(text))
    all_ok &= check_params(results, "T2 mixed PDF (embedded header + scanned table)")

    # ---- T3: faint / light-grey text image ----
    text = extract_text((FIXTURES / "faint_lab.png").read_bytes(), "faint_lab.png")
    results = analyze_parameters(extract_parameters(text))
    found = {r["parameter"] for r in results}
    ok = len(found) >= 8
    print(f"[{'PASS' if ok else 'FAIL'}] T3 faint text: {len(found)}/10 found"
          + (f" | missing: {', '.join(n for n, *_ in ROWS if n not in found)}" if not ok else ""))
    all_ok &= ok

    # ---- T4: parser text cases (Indian formats, range-before-value) ----
    cases = [
        ("Platelet Count 1,45,000 cells/cumm 150 - 450",
         "Platelet Count", 145.0, "Slightly Low"),  # 3% below 150 -> Slightly Low (Pro 6)
        ("Platelet Count 2.8 Lakhs/cumm 150 - 450",
         "Platelet Count", 280.0, "Normal"),
        ("WBC Count 0.09 Lakhs/cumm 4.0 - 11.0",
         "WBC Count", 9.0, "Normal"),
        ("WBC Count 7,200 cells/uL 4.0 - 11.0",
         "WBC Count", 7.2, "Normal"),
        ("Platelet Count 2.5 lakh/uL 150 - 450",
         "Platelet Count", 250.0, "Normal"),
        ("Hemoglobin 12.0-15.5 13.5 g/dL",
         "Hemoglobin", 13.5, "Normal"),
        ("Hemoglobin 13.5 g/dL 12.0 - 17.5",
         "Hemoglobin", 13.5, "Normal"),
        ("Total Cholesterol 230 mg/dL 0 - 200",
         "Total Cholesterol", 230.0, "Slightly High"),  # 15% over -> Slightly High (Pro 6)
        ("Platelet Count 380 10^3/uL 150 - 450",
         "Platelet Count", 380.0, "Normal"),
    ]
    for text_in, name, want_value, want_status in cases:
        res = analyze_parameters(extract_parameters(text_in))
        got = next((r for r in res if r["parameter"] == name), None)
        ok = got is not None and abs(got["value"] - want_value) < 0.05 and got["status"] == want_status
        print(f"[{'PASS' if ok else 'FAIL'}] T4 parser {name!r} from {text_in[:45]!r}: "
              f"got {None if got is None else (got['value'], got['status'])} want ({want_value}, {want_status})")
        all_ok &= ok

    # ---- T5: plain text PDF regression ----
    text = extract_text((FIXTURES / "text_lab.pdf").read_bytes(), "text_lab.pdf")
    results = analyze_parameters(extract_parameters(text))
    all_ok &= check_params(results, "T5 plain text PDF (regression)")

    # ---- T6: the user's postprandial PDF ----
    raw, _info = extract_document(PPBS_PDF.read_bytes(), "ppbs.pdf")
    params = extract_parameters(raw)
    results = analyze_parameters(params)
    qual = extract_qualitative_findings(raw)
    by_name = {r["parameter"]: r for r in results}
    ppbs = by_name.get("Postprandial Blood Sugar")
    ok = (len(results) == 1 and ppbs is not None and ppbs["value"] == 198.0
          and ppbs["unit"] == "mg/dL" and ppbs["status"] == "High"
          and "prediabetes" in (ppbs.get("note") or "").lower()
          and "Fasting Blood Glucose" not in by_name)
    print(f"[{'PASS' if ok else 'FAIL'}] T6 PPBS PDF: {len(results)} numeric param(s); "
          f"PPBS={None if ppbs is None else (ppbs['value'], ppbs['status'])} "
          f"note={None if ppbs is None else ppbs.get('note', '')[:40]!r} "
          f"false FBG={'Fasting Blood Glucose' in by_name}")
    all_ok &= ok
    qmap = {q["parameter"]: q for q in qual}
    ok = (qmap.get("Urine Glucose", {}).get("value_text") == "+1"
          and qmap.get("Urine Glucose", {}).get("status") == "Present"
          and qmap.get("Urine Ketone Bodies", {}).get("value_text") == "Absent"
          and qmap.get("Urine Ketone Bodies", {}).get("status") == "Normal")
    print(f"[{'PASS' if ok else 'FAIL'}] T6 qualitative: {qual}")
    all_ok &= ok

    # ---- T7: parser edge cases (headings, wrapped qualifiers) ----
    edge_cases = [
        ("1. Postprandial Blood Glucose (2 Hours After Meal)",
         "Postprandial Blood Sugar", None),
        ("Postprandial Blood Sugar (PPBS, 2 hrs) 198 mg/dL Under 140",
         "Postprandial Blood Sugar", 198.0),
        ("Postprandial Blood Sugar (PPBS, 2    198          Under 140            mg/dL      High",
         "Postprandial Blood Sugar", 198.0),
        ("2. Postprandial Urine Sugar Analysis",
         "Postprandial Blood Sugar", None),
        ("Recommendation: Review alongside Fasting Blood Sugar (Before Eat) and HbA1c results",
         "Fasting Blood Glucose", None),
        ("Finding: Elevated 2-hour postprandial blood glucose (198 mg/dL) with mild postprandial glycosuria (+1)",
         "Postprandial Blood Sugar", None),
    ]
    for text_in, name, want_value in edge_cases:
        res = extract_parameters(text_in)
        got = next((r for r in res if r["parameter"] == name), None)
        got_value = None if got is None else got["value"]
        ok = got_value == want_value
        print(f"[{'PASS' if ok else 'FAIL'}] T7 edge {name!r} from {text_in[:50]!r}: "
              f"got {got_value} want {want_value}")
        all_ok &= ok

    # ---- T11: Pro 4 new tests (one-line report rows) ----
    new_tests = [
        ("Neutrophils 55 % 40 - 60", "Neutrophils", 55.0, "Normal"),
        ("Neutrophils 3.5 10^3/uL 1.5 - 8.0", "Neutrophils", 3.5, "Normal"),
        ("Neutrophils 85 % 40 - 60", "Neutrophils", 85.0, "High"),
        ("Neutrophils 3500 cells/uL 1.5 - 8.0", "Neutrophils", 3.5, "Normal"),
        ("Lymphocytes 25 % 20 - 40", "Lymphocytes", 25.0, "Normal"),
        ("Lymphocytes 0.8 10^3/uL 1.0 - 4.0", "Lymphocytes", 0.8, "Slightly Low"),  # exactly 20% below -> Slightly Low (Pro 6)
        ("Monocytes 5 % 2 - 8", "Monocytes", 5.0, "Normal"),
        ("Eosinophils 6 % 1 - 4", "Eosinophils", 6.0, "High"),
        ("Basophils 0.5 % 0.5 - 1", "Basophils", 0.5, "Normal"),
        ("MCV 88 fL 80 - 100", "MCV", 88.0, "Normal"),
        ("MCH 30 pg 27 - 33", "MCH", 30.0, "Normal"),
        ("MCHC 34 g/dL 32 - 36", "MCHC", 34.0, "Normal"),
        ("RDW 13.2 % 11.5 - 14.5", "RDW", 13.2, "Normal"),
        ("Hematocrit 42 % 36 - 54", "Hematocrit", 42.0, "Normal"),
        ("Free T3 3.1 pg/mL 2.3 - 4.2", "Free T3", 3.1, "Normal"),
        ("Free T4 1.2 ng/dL 0.8 - 1.8", "Free T4", 1.2, "Normal"),
        ("Total T3 120 ng/dL 80 - 200", "Total T3", 120.0, "Normal"),
        ("Total T4 8 ug/dL 5 - 12", "Total T4", 8.0, "Normal"),
        ("Total T4 8 µg/dL 5 - 12", "Total T4", 8.0, "Normal"),
        ("Troponin I <0.04 ng/mL", "Troponin I", 0.04, "Normal"),
        ("Troponin I 0.5 ng/mL", "Troponin I", 0.5, "High"),
        ("CK-MB 3 ng/mL 0 - 5", "CK-MB", 3.0, "Normal"),
        ("BNP 85 pg/mL 0 - 100", "BNP", 85.0, "Normal"),
        ("CRP 4 mg/L 0 - 10", "CRP", 4.0, "Normal"),
        ("hs-CRP 2.0 mg/L 0 - 3", "hs-CRP", 2.0, "Normal"),
        ("ESR 12 mm/hr 0 - 20", "ESR", 12.0, "Normal"),
        ("Ferritin 120 ng/mL 10 - 300", "Ferritin", 120.0, "Normal"),
        ("Serum Iron 90 ug/dL 50 - 175", "Serum Iron", 90.0, "Normal"),
        ("TIBC 320 ug/dL 250 - 450", "TIBC", 320.0, "Normal"),
        ("Folate 8 ng/mL 2.7 - 17", "Folate", 8.0, "Normal"),
        ("Chloride 102 mEq/L 98 - 106", "Chloride", 102.0, "Normal"),
        ("Bicarbonate 24 mEq/L 22 - 26", "Bicarbonate", 24.0, "Normal"),
        ("Phosphorus 3.5 mg/dL 2.5 - 4.5", "Phosphorus", 3.5, "Normal"),
        ("Magnesium 1.9 mg/dL 1.7 - 2.2", "Magnesium", 1.9, "Normal"),
        ("Magnesium 1.6 mEq/L 1.3 - 2.1", "Magnesium", 1.6, "Normal"),
        ("Direct Bilirubin 0.2 mg/dL 0.0 - 0.3", "Direct Bilirubin", 0.2, "Normal"),
        ("GGT 30 U/L 5 - 61", "GGT", 30.0, "Normal"),
        ("LDH 200 U/L 140 - 280", "LDH", 200.0, "Normal"),
        ("BUN 14 mg/dL 7 - 20", "BUN", 14.0, "Normal"),
        ("VLDL 25 mg/dL 5 - 40", "VLDL", 25.0, "Normal"),
        ("PSA 2.1 ng/mL 0 - 4", "PSA", 2.1, "Normal"),
        ("Urine pH 6.0", "Urine pH", 6.0, "Normal"),
        ("Urine Specific Gravity 1.020", "Urine Specific Gravity", 1.02, "Normal"),
        ("Urine Specific Gravity 1.035", "Urine Specific Gravity", 1.035, "Slightly High"),  # 0.5% over -> Slightly High (Pro 6)
    ]
    ok = True
    for text_in, name, want_value, want_status in new_tests:
        res = analyze_parameters(extract_parameters(text_in))
        got = next((r for r in res if r["parameter"] == name), None)
        good = got is not None and abs(got["value"] - want_value) < 0.05 and got["status"] == want_status
        if not good:
            ok = False
            print(f"  T11 {name!r} from {text_in[:40]!r}: got "
                  f"{None if got is None else (got['value'], got['status'])} want ({want_value}, {want_status})")
    print(f"[{'PASS' if ok else 'FAIL'}] T11 Pro 4 new numeric tests ({len(new_tests)} rows)")
    all_ok &= ok
    # Alias-confusion negatives: a row must never be claimed by the wrong test.
    not_parsed = [
        ("Free T3 3.1 pg/mL", "Total T3"),
        ("Free T4 1.2 ng/dL", "Total T4"),
        ("hs-CRP 0.8 mg/L", "CRP"),
        ("T3 Uptake 30 %", "Total T3"),
        ("Blood Urea Nitrogen 14 mg/dL", "Urea"),
        ("Mean Corpuscular Hemoglobin Concentration 34 g/dL", "MCH"),
        ("Free PSA 0.8 ng/mL", "PSA"),
        ("NT-proBNP 80 pg/mL", "BNP"),
        ("RDW-SD 42 fL", "RDW"),
        ("Total Iron Binding Capacity 320 ug/dL", "Serum Iron"),
    ]
    ok = True
    for text_in, wrong in not_parsed:
        names = [r["parameter"] for r in extract_parameters(text_in)]
        if wrong in names:
            ok = False
            print(f"  T11 negative {text_in[:40]!r}: wrongly parsed as {wrong} (got {names})")
    print(f"[{'PASS' if ok else 'FAIL'}] T11b alias-confusion negatives ({len(not_parsed)} rows)")
    all_ok &= ok
    # New qualitative findings.
    qual_cases = [
        ("Urine Protein Trace", "Urine Protein", "Trace", "Normal"),
        ("Urine Protein +1", "Urine Protein", "+1", "Present"),
        ("Urine Protein 1+", "Urine Protein", "1+", "Present"),
        ("Urine Blood Negative", "Urine Blood", "Negative", "Normal"),
        ("Urine Leukocytes Negative", "Urine Leukocytes", "Negative", "Normal"),
        ("Urine Nitrites Positive", "Urine Nitrites", "Positive", "Present"),
        ("Urine Nitrites Negative", "Urine Nitrites", "Negative", "Normal"),
        ("Urine Bilirubin Negative", "Urine Bilirubin", "Negative", "Normal"),
        ("Urobilinogen Normal", "Urobilinogen", "Normal", "Normal"),
        ("Urobilinogen +1", "Urobilinogen", "+1", "Present"),
        ("Urine Glucose Trace", "Urine Glucose", "Trace", "Present"),
        ("Urine Glucose Normal", "Urine Glucose", "Normal", "Normal"),
    ]
    ok = True
    for text_in, name, want_value, want_status in qual_cases:
        got = next((q for q in extract_qualitative_findings(text_in) if q["parameter"] == name), None)
        good = got is not None and got["value_text"] == want_value and got["status"] == want_status
        if not good:
            ok = False
            print(f"  T11c {name!r} from {text_in[:40]!r}: got {got} want ({want_value}, {want_status})")
    print(f"[{'PASS' if ok else 'FAIL'}] T11c Pro 4 new qualitative findings ({len(qual_cases)} rows)")
    all_ok &= ok

    # ---- T12: decimal commas ----
    comma_cases = [
        ("Hemoglobin 13,5 g/dL", "Hemoglobin", 13.5, "Normal"),
        ("Vitamin D 25,5 ng/mL", "Vitamin D", 25.5, "Normal"),
        ("Creatinine 1,25 mg/dL", "Creatinine", 1.25, "Normal"),
        ("Platelet Count 12,500 cells/cumm 150 - 450", "Platelet Count", 12.5, "Low"),
        ("Platelet Count 2.5 lakh/uL 150 - 450", "Platelet Count", 250.0, "Normal"),
        ("WBC Count 7,200 cells/uL 4.0 - 11.0", "WBC Count", 7.2, "Normal"),
    ]
    ok = True
    for text_in, name, want_value, want_status in comma_cases:
        res = analyze_parameters(extract_parameters(text_in))
        got = next((r for r in res if r["parameter"] == name), None)
        good = got is not None and abs(got["value"] - want_value) < 0.05 and got["status"] == want_status
        if not good:
            ok = False
            print(f"  T12 {name!r} from {text_in[:40]!r}: got "
                  f"{None if got is None else (got['value'], got['status'])} want ({want_value}, {want_status})")
    # Direct unit checks of the comma rule.
    for token, want in [("5,6", 5.6), ("1,25", 1.25), ("0,04", 0.04),
                        ("12,500", 12500.0), ("1,45,000", 145000.0), ("13.5", 13.5)]:
        if _to_float(token) != want:
            ok = False
            print(f"  T12 _to_float({token!r}) = {_to_float(token)}, want {want}")
    for text_in, want in [("5,6-7,8", (5.6, 7.8)), ("4,000-11,000", (4000.0, 11000.0))]:
        got = _parse_range(text_in)
        if got is None or (got[0], got[1]) != want:
            ok = False
            print(f"  T12 _parse_range({text_in!r}) = {got}, want {want}")
    print(f"[{'PASS' if ok else 'FAIL'}] T12 decimal commas ({len(comma_cases)} rows + _to_float/_parse_range)")
    all_ok &= ok

    # ---- T13: qualitative findings inside the analyses ----
    older = {"label": "Report 1", "created_at": "2026-12-05 10:00:00",
             "results": [{"parameter": "Hemoglobin", "value": 13.5, "unit": "g/dL", "status": "Normal"}],
             "qualitative": [
                 {"parameter": "Urine Glucose", "value_text": "+1", "reference": "Absent", "status": "Present"},
                 {"parameter": "Urine Ketone Bodies", "value_text": "Absent", "reference": "Absent", "status": "Normal"},
                 {"parameter": "Urine Protein", "value_text": "+1", "reference": "Absent", "status": "Present"},
                 {"parameter": "Urine Blood", "value_text": "+1", "reference": "Absent", "status": "Present"}]}
    newer = {"label": "Report 2", "created_at": "2026-12-06 10:00:00",
             "results": [{"parameter": "Hemoglobin", "value": 14.0, "unit": "g/dL", "status": "Normal"}],
             "qualitative": [
                 {"parameter": "Urine Glucose", "value_text": "Absent", "reference": "Absent", "status": "Normal"},
                 {"parameter": "Urine Ketone Bodies", "value_text": "Absent", "reference": "Absent", "status": "Normal"},
                 {"parameter": "Urine Protein", "value_text": "Trace", "reference": "Absent", "status": "Normal"},
                 {"parameter": "Urine Blood", "value_text": "+2", "reference": "Absent", "status": "Present"}]}
    comp = compare_reports(older, newer)
    qtrends = {r["parameter"]: r["trend"] for r in comp["qual_rows"]}
    # Trend is by status: Present -> Normal is Improved (so protein +1 ->
    # Trace counts as Improved), Normal -> Present is Worsened, the same
    # value text is Unchanged, and any other change (+1 -> +2) is Changed.
    ok = (qtrends.get("Urine Glucose") == "Improved"
          and qtrends.get("Urine Ketone Bodies") == "Unchanged"
          and qtrends.get("Urine Protein") == "Improved"
          and qtrends.get("Urine Blood") == "Changed"
          and comp["improved"] == 2 and comp["unchanged"] == 2 and comp["worsened"] == 0
          and len(comp["rows"]) == 1)
    print(f"[{'PASS' if ok else 'FAIL'}] T13a compare qualitative: trends={qtrends} "
          f"improved={comp['improved']} unchanged={comp['unchanged']} worsened={comp['worsened']}")
    all_ok &= ok
    s1 = build_health_summary({"name": "Test"}, [older])
    s2 = build_health_summary({"name": "Test"}, [older, newer])
    ok = (s1["total_parameters"] == 5 and len(s1["flagged"]) == 3
          and {f["parameter"] for f in s1["flagged"]} == {"Urine Glucose", "Urine Protein", "Urine Blood"}
          and s2["total_parameters"] == 5 and len(s2["flagged"]) == 1
          and s2["flagged"][0]["parameter"] == "Urine Blood"
          and any("Urine Glucose changed from +1" in line for line in s2["lines"]))
    print(f"[{'PASS' if ok else 'FAIL'}] T13b health summary: older total={s1['total_parameters']} "
          f"flagged={len(s1['flagged'])}; both total={s2['total_parameters']} flagged={len(s2['flagged'])}")
    all_ok &= ok
    prep = consultation_prep(older["results"], older["label"], qualitative=older["qualitative"])
    ok = (len(prep["flagged"]) == 3 and "Other findings: 4" in prep["summary"]
          and "Urine Glucose: +1" in prep["summary"])
    print(f"[{'PASS' if ok else 'FAIL'}] T13c doctor prep: flagged={len(prep['flagged'])} "
          f"summary mentions other findings: {'Other findings: 4' in prep['summary']}")
    all_ok &= ok

    # ---- T8: reminders (temp DB) ----
    tmp_db = Path(tempfile.mkdtemp()) / "reminders.db"
    db.DB_PATH = tmp_db
    db.init_db()
    time_cases = [
        ((12, 0, "AM"), "00:00"), ((12, 30, "AM"), "00:30"),
        ((12, 0, "PM"), "12:00"), ((12, 59, "PM"), "12:59"),
        ((1, 0, "PM"), "13:00"), ((11, 45, "PM"), "23:45"),
        ((9, 5, "AM"), "09:05"), ((1, 0, "AM"), "01:00"),
    ]
    ok = True
    for (h, m, ap), want in time_cases:
        got = db.to_24h(h, m, ap)
        if got != want:
            ok = False
            print(f"  to_24h({h}:{m:02d} {ap}) = {got}, want {want}")
    display_cases = [("00:00", "12:00 AM"), ("00:30", "12:30 AM"), ("12:00", "12:00 PM"),
                     ("12:59", "12:59 PM"), ("13:05", "1:05 PM"), ("09:05", "9:05 AM"),
                     ("23:45", "11:45 PM")]
    for t24, want in display_cases:
        got = db.to_12h(t24)
        if got != want:
            ok = False
            print(f"  to_12h({t24}) = {got}, want {want}")
    print(f"[{'PASS' if ok else 'FAIL'}] T8a 12h <-> 24h conversion (15 edge cases)")
    all_ok &= ok
    db.add_reminder("Medicine", "Past", "2026-12-05", "08:00")
    db.add_reminder("Medicine", "Future", "2026-12-05", "23:00")
    db.add_reminder("Medicine", "DailyPast", "2026-12-01", "08:00", repeat="daily", alarm_minutes=15)
    db.add_reminder("Medicine", "WeeklyPast", "2026-11-28", "08:00", repeat="weekly")
    db.add_reminder("Medicine", "WeeklyWrongDay", "2026-11-27", "08:00", repeat="weekly")
    due = {r["title"] for r in db.reminders_due_now("2026-12-05", "10:00")}
    ok = due == {"Past", "DailyPast", "WeeklyPast"}
    print(f"[{'PASS' if ok else 'FAIL'}] T8b due-now at 10:00: {sorted(due)} "
          f"(Future + WeeklyWrongDay must NOT be due)")
    all_ok &= ok
    daily = next(r for r in db.get_reminders() if r["title"] == "DailyPast")
    ics = db.reminder_to_ics(daily)
    ok = "RRULE:FREQ=DAILY" in ics and "TRIGGER:-PT15M" in ics
    print(f"[{'PASS' if ok else 'FAIL'}] T8c .ics daily repeat: RRULE + VALARM(15m) present: {ok}")
    all_ok &= ok
    weekly = next(r for r in db.get_reminders() if r["title"] == "WeeklyPast")
    ics2 = db.reminder_to_ics(weekly)
    ok = "RRULE:FREQ=WEEKLY;BYDAY=SA" in ics2 and "TRIGGER:-PT0M" in ics2
    print(f"[{'PASS' if ok else 'FAIL'}] T8d .ics weekly repeat: BYDAY=SA + VALARM(0m) present: {ok}")
    all_ok &= ok
    # Old-style reminder rows (no repeat/alarm) still save and export.
    rid = db.add_reminder("Appointment", "Plain", "2026-12-06", "09:30")
    plain = next(r for r in db.get_reminders() if r["id"] == rid)
    ok = plain["repeat"] == "once" and plain["alarm_minutes"] == 0 \
        and "RRULE" not in db.reminder_to_ics(plain)
    print(f"[{'PASS' if ok else 'FAIL'}] T8e old-style reminder defaults (once / at the time, no RRULE)")
    all_ok &= ok

    # ---- T13d: history counts numeric + qualitative together ----
    db.save_analysis("Report 1", older["results"], qualitative=older["qualitative"])
    db.save_analysis("Report 2", newer["results"], qualitative=newer["qualitative"])
    hist = {h["label"]: h["parameters_detected"] for h in db.get_history()}
    ok = hist.get("Report 1") == 5 and hist.get("Report 2") == 5
    print(f"[{'PASS' if ok else 'FAIL'}] T13d history parameters_detected: {hist} (want 5 + 5)")
    all_ok &= ok

    # ---- T9: MediX multilingual replies ----
    import re as _re
    script_ok = {
        "ta": lambda s: bool(_re.search(r"[\u0b80-\u0bff]", s)),
        "hi": lambda s: bool(_re.search(r"[\u0900-\u097f]", s)),
        "te": lambda s: bool(_re.search(r"[\u0c00-\u0c7f]", s)),
        "en": lambda s: s.isascii(),
    }
    topics = [
        ("hemoglobin", {"en": "what is hemoglobin?", "ta": "ஹீமோகுளோபின் என்றால் என்ன?",
                        "hi": "हीमोग्लोबिन क्या है?", "te": "హీమోగ్లోబిన్ అంటే ఏమిటి?"}),
        ("glucose", {"en": "what is sugar?", "ta": "சர்க்கரை என்றால் என்ன?",
                     "hi": "शुगर क्या है?", "te": "చక్కెర అంటే ఏమిటి?"}),
        ("cholesterol", {"en": "what is cholesterol?", "ta": "கொலஸ்ட்ரால் என்றால் என்ன?",
                         "hi": "कोलेस्ट्रॉल क्या है?", "te": "కొలెస్ట్రాల్ అంటే ఏమిటి?"}),
        ("medicine", {"en": "which medicine?", "ta": "மருந்து எது?",
                      "hi": "कौन सी दवा?", "te": "ఏ మందు?"}),
        ("emergency", {"en": "I have chest pain", "ta": "நெஞ்சு வலி",
                       "hi": "सीने में दर्द", "te": "ఛాతీ నొప్పి"}),
        ("default", {"en": "hello", "ta": "வணக்கம்", "hi": "नमस्ते", "te": "నమస్కారం"}),
    ]
    ok = True
    for _topic, qs in topics:
        for lang, q in qs.items():
            reply = medix_reply(q, lang=lang)
            if not script_ok[lang](reply):
                ok = False
                print(f"  medix_reply({q!r}, lang={lang}) not in {lang} script: {reply[:60]!r}")
    # "My report" lists values in every language.
    sample = [{"parameter": "Hemoglobin", "value": 16.8, "unit": "g/dL", "status": "Normal"}]
    for lang, q in [("ta", "என் அறிக்கை"), ("hi", "मेरी रिपोर्ट"), ("te", "నా రిపోర్టు"), ("en", "my report")]:
        reply = medix_reply(q, sample, lang=lang)
        if "16.8" not in reply or not script_ok[lang](reply):
            ok = False
            print(f"  my-report reply lang={lang} bad: {reply[:60]!r}")
    # English replies are unchanged from Pro 2.
    if "Hemoglobin is a protein in red blood cells that carries oxygen." not in medix_reply("hemoglobin?"):
        ok = False
        print("  English hemoglobin reply changed!")
    print(f"[{'PASS' if ok else 'FAIL'}] T9 MediX replies in en/ta/hi/te (6 topics x 4 langs + my-report)")
    all_ok &= ok

    # ---- T10: voice auto-detect ----
    ok = (detect_script_lang("சர்க்கரை என்றால் என்ன?") == "ta"
          and detect_script_lang("हीमोग्लोबिन क्या है?") == "hi"
          and detect_script_lang("కొలెస్ట్రాల్ అంటే ఏమిటి?") == "te"
          and detect_script_lang("what is hemoglobin?") is None
          and detect_script_lang("a") is None)
    print(f"[{'PASS' if ok else 'FAIL'}] T10a script detection (ta/hi/te/en)")
    all_ok &= ok

    # Canned-transcript selection: mock Google STT per language.
    import speech_recognition as sr
    canned = {
        "ta-IN": {"alternative": [{"transcript": "சர்க்கரை என்றால் என்ன?", "confidence": 0.9}]},
        "hi-IN": {"alternative": [{"transcript": "हीमोग्लोबिन क्या है?", "confidence": 0.88}]},
        "en-IN": {"alternative": [{"transcript": "what is sugar", "confidence": 0.95}]},
    }

    def fake_recognize(self, audio, language="en-IN", show_all=False, **kw):
        result = canned.get(language)
        if result is None:
            raise sr.UnknownValueError()
        return result

    wav = silence_wav()
    with mock.patch.object(sr.Recognizer, "recognize_google", fake_recognize):
        # Tamil script from ta-IN beats higher-confidence English.
        canned["ta-IN"] = {"alternative": [{"transcript": "சர்க்கரை என்றால் என்ன?", "confidence": 0.9}]}
        canned["en-IN"] = {"alternative": [{"transcript": "what is sugar", "confidence": 0.95}]}
        canned.pop("hi-IN", None)
        txt, lang = transcribe_audio_auto(wav, ui_language="en-IN")
        ok = lang == "ta" and "சர்க்கரை" in txt
        print(f"[{'PASS' if ok else 'FAIL'}] T10b auto-detect Tamil (script signal beats 0.95 English): {txt!r} -> {lang}")
        all_ok &= ok
        # Hindi the same way.
        canned["ta-IN"] = None
        canned["hi-IN"] = {"alternative": [{"transcript": "हीमोग्लोबिन क्या है?", "confidence": 0.88}]}
        canned["en-IN"] = {"alternative": [{"transcript": "what is hemoglobin", "confidence": 0.95}]}
        canned.pop("ta-IN", None)
        txt, lang = transcribe_audio_auto(wav, ui_language="en-IN")
        ok = lang == "hi" and "हीमोग्लोबिन" in txt
        print(f"[{'PASS' if ok else 'FAIL'}] T10c auto-detect Hindi: {txt!r} -> {lang}")
        all_ok &= ok
        # No script signal anywhere: highest confidence wins (Latin transliteration).
        canned["ta-IN"] = {"alternative": [{"transcript": "sugar enna", "confidence": 0.91}]}
        canned["en-IN"] = {"alternative": [{"transcript": "sugar", "confidence": 0.6}]}
        canned.pop("hi-IN", None)
        txt, lang = transcribe_audio_auto(wav, ui_language="en-IN")
        ok = lang == "ta" and txt == "sugar enna"
        print(f"[{'PASS' if ok else 'FAIL'}] T10d confidence fallback (no script): {txt!r} -> {lang}")
        all_ok &= ok
        # Nothing understood anywhere -> clear RuntimeError, not a crash.
        canned.clear()
        try:
            transcribe_audio_auto(wav, ui_language="en-IN")
            ok = False
            print("[FAIL] T10e no-transcript case did not raise")
        except RuntimeError as exc:
            ok = "couldn't understand" in str(exc)
            print(f"[{'PASS' if ok else 'FAIL'}] T10e no-transcript -> RuntimeError: {exc}")
        all_ok &= ok

    # Live end-to-end attempt with gTTS audio (honest if rate-limited).
    try:
        from gtts import gTTS
        buf = io.BytesIO()
        gTTS(text="சர்க்கரை என்றால் என்ன?", lang="ta").write_to_fp(buf)
        txt, lang = transcribe_audio_auto(buf.getvalue(), ui_language="en-IN")
        ok = lang == "ta"
        print(f"[{'PASS' if ok else 'FAIL'}] T10f LIVE gTTS Tamil -> STT auto-detect: {txt!r} -> {lang}")
        all_ok &= ok
    except Exception as exc:  # gTTS 429 etc. — network limit, not a code failure
        print(f"[SKIP] T10f LIVE gTTS Tamil -> STT auto-detect: {type(exc).__name__}: {exc} "
              f"(gTTS rate-limited from this VM; T10b-e cover the selection logic with canned transcripts)")

    print(f"\nRANGES: {len(RANGES)} single-form numeric tests (expect 57); "
          f"DUAL_RANGES: {len(DUAL_RANGES)} dual-form tests (expect 6); "
          f"total numeric: {len(RANGES) + len(DUAL_RANGES)} (expect 63)")
    all_ok &= len(RANGES) == 57 and len(DUAL_RANGES) == 6
    print("\nALL PASS" if all_ok else "\nSOME CHECKS FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
