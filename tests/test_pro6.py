"""Pro 6 checks for MediScan AI Aurora Pro 6.

Usage:
    python tests/test_pro6.py [project_dir]
Default project_dir is the parent of this tests/ folder.
Exit code 0 when every check passes.

Covers:
  T14  raw-count conversion (Bug 1): bare "/uL" / "/µL" divides by 1000
       only when the magnitude proves a raw count; the printed-range
       tiebreak; all previously fixed cases still pass.
  T15  severity colours: the 20% rule, incl. the exact 20% boundary,
       low == 0 guard, and the user's own report examples.
  T16  analytics position chart (Bug 2): position = (value-low) /
       (high-low) * 100, clamped to [-50, 150]; 245 -> ~32%; the raw
       245000 never appears as a plotted value.
  T17  qualitative-reference visibility: summary lines, compare rows,
       doctor pack (+ PDF) and the analytics "Other findings" data all
       show the real reference ("normally Absent" / "Negative" /
       "Normal"), even for old saved rows that lack "reference".
  T18  compare trends with Slightly statuses: Normal -> Slightly High
       is Worsened, Slightly High -> Normal is Improved.
  T19  gauges use the severity colours (Slightly amber, High/Low red).
  T20  bare "cholesterol" alias must not claim an LDL/HDL row (found
       while building the Pro 6 synthetic report).
"""
import sys
from pathlib import Path

PROJECT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(PROJECT))

from modules.analyzer import analyze_parameters, severity_status  # noqa: E402
from modules.document_reader import extract_text  # noqa: E402
from modules.features import build_health_summary, compare_reports, consultation_prep  # noqa: E402
from modules.gauges import gauge_figure, position_in_range  # noqa: E402
from modules.i18n import status_word  # noqa: E402
from modules.pdf_report import create_doctor_pack_pdf, create_pdf_report  # noqa: E402
from modules.report_parser import (  # noqa: E402
    extract_parameters,
    extract_qualitative_findings,
    qualitative_reference,
)


def _analysed(text):
    return analyze_parameters(extract_parameters(text))


def main():
    all_ok = True

    # ---- T14: raw-count conversion (Bug 1) ----
    raw_cases = [
        # (report text, parameter, want value, want unit, want status)
        ("Platelet Count 2,45,000 /µL 1,50,000-4,50,000", "Platelet Count", 245.0, "10^3/uL", "Normal"),
        ("Platelet Count 2,45,000 /µL", "Platelet Count", 245.0, "10^3/uL", "Normal"),
        ("WBC Count 6,800 /µL 4,000-11,000", "WBC Count", 6.8, "10^3/uL", "Normal"),
        ("RBC Count 49,20,000 /µL 42,00,000-62,00,000", "RBC Count", 4.92, "10^6/uL", "Normal"),
        ("Platelet Count 2.5 lakh/uL 150 - 450", "Platelet Count", 250.0, "10^3/uL", "Normal"),
        ("WBC Count 7,200 cells/uL 4.0 - 11.0", "WBC Count", 7.2, "10^3/uL", "Normal"),
        ("Platelet Count 380 10*3/uL 150 - 450", "Platelet Count", 380.0, "10^3/uL", "Normal"),
        ("WBC Count 6.8 10^3/uL 4.5 - 11.0", "WBC Count", 6.8, "10^3/uL", "Normal"),
        ("RBC Count 4.92 10^6/uL 4.2 - 6.2", "RBC Count", 4.92, "10^6/uL", "Normal"),
        ("Platelet Count 380 /uL 150 - 450", "Platelet Count", 380.0, "/uL", "Normal"),
        ("WBC Count 7200 /µL", "WBC Count", 7.2, "10^3/uL", "Normal"),
        # Printed-range tiebreak: value 800 is ambiguous, but the
        # printed range 4,000-11,000 is raw counts -> divide (0.8).
        ("WBC Count 800 /µL 4,000-11,000", "WBC Count", 0.8, "10^3/uL", "Low"),
        # Tiebreak divides the printed range too (display transparency).
        ("Platelet Count 2,45,000 /µL 1,50,000-4,50,000", "Platelet Count", 245.0, "10^3/uL", "Normal"),
    ]
    ok = True
    for text_in, name, want_value, want_unit, want_status in raw_cases:
        res = _analysed(text_in)
        got = next((r for r in res if r["parameter"] == name), None)
        good = (got is not None and abs(got["value"] - want_value) < 0.05
                and got["unit"] == want_unit and got["status"] == want_status)
        if not good:
            ok = False
            print(f"  T14 {name!r} from {text_in[:45]!r}: got "
                  f"{None if got is None else (got['value'], got['unit'], got['status'])} "
                  f"want ({want_value}, {want_unit}, {want_status})")
    # The tiebreak also scales the stored printed range: 1,50,000-4,50,000
    # becomes "150–450" (the analyser still flags against built-ins).
    parsed = extract_parameters("Platelet Count 2,45,000 /µL 1,50,000-4,50,000")
    row = next(r for r in parsed if r["parameter"] == "Platelet Count")
    if row["reported_reference_range"] != "150–450":
        ok = False
        print(f"  T14 printed range not scaled: {row['reported_reference_range']!r} want '150–450'")
    print(f"[{'PASS' if ok else 'FAIL'}] T14 raw-count conversion ({len(raw_cases)} rows + printed-range tiebreak)")
    all_ok &= ok

    # ---- T15: severity colours (the 20% rule) ----
    sev_cases = [
        # (value, low, high, want status) — the user's own report first.
        (104, 70, 99, "Slightly High"),    # FBG 104: 5% over
        (212, 0, 200, "Slightly High"),    # Total Cholesterol 212: 6% over
        (5.8, 4, 5.6, "Slightly High"),    # HbA1c 5.8: 3.6% over
        (138, 0, 100, "High"),             # LDL 138: 38% over
        (134, 70, 99, "High"),             # FBG 134: 35% over
        (198, 0, 139, "High"),             # PPBS 198: 42% over
        (15, 20, 100, "Low"),              # Vitamin D 15: 25% below
        (11, 12, 17.5, "Slightly Low"),    # Hemoglobin 11: 8% below
        (120, 0, 100, "Slightly High"),    # exactly 20% over -> Slightly
        (9.6, 12, 17.5, "Slightly Low"),   # exactly 20% below -> Slightly
        (100, 0, 100, "Normal"),
        (70, 70, 99, "Normal"),
        (99, 70, 99, "Normal"),
        (12, 0, 10, "Slightly High"),      # CRP 12: exactly 20% over
        (0.5, 0, 0.04, "High"),            # Troponin I 0.5: far over
        (1.035, 1.005, 1.030, "Slightly High"),  # Urine SG 1.035: 0.5% over
    ]
    ok = True
    for value, low, high, want in sev_cases:
        got = severity_status(value, low, high)
        if got != want:
            ok = False
            print(f"  T15 severity({value}, {low}, {high}) = {got!r}, want {want!r}")
    # low == 0 guard: a value below a 0 low cannot divide by zero.
    if severity_status(-1, 0, 200) != "Low":
        ok = False
        print("  T15 low==0 guard failed")
    # i18n: the Slightly words translate in all four languages.
    for lang in ("en", "ta", "hi", "te"):
        if status_word("Slightly High", lang) == "Slightly High" and lang != "en":
            ok = False
            print(f"  T15 status_word('Slightly High', {lang!r}) not translated")
        if status_word("Slightly Low", lang) == "Slightly Low" and lang != "en":
            ok = False
            print(f"  T15 status_word('Slightly Low', {lang!r}) not translated")
    print(f"[{'PASS' if ok else 'FAIL'}] T15 severity 20% rule ({len(sev_cases)} cases + low==0 guard + i18n)")
    all_ok &= ok

    # ---- T16: analytics position chart (Bug 2) ----
    results = _analysed(
        "Platelet Count 2,45,000 /µL 1,50,000-4,50,000\n"
        "Fasting Blood Glucose 104 mg/dL 70 - 99\n"
        "LDL Cholesterol 138 mg/dL 0 - 100\n"
        "Total Cholesterol 212 mg/dL 0 - 200\n"
        "HbA1c 5.8 % 4 - 5.6\n"
        "Vitamin D 15 ng/mL 20 - 100\n")
    by_name = {r["parameter"]: r for r in results}
    ok = True
    pos = position_in_range(by_name["Platelet Count"])
    if pos is None or abs(pos - 31.7) > 0.5:
        ok = False
        print(f"  T16 platelet position = {pos}, want ~31.7 (245 inside 150–450)")
    # The plotted data is positions, never raw values: no plotted value
    # may be 245000 (or any raw count) — every position is in [-50, 150].
    positions = {r["parameter"]: position_in_range(r) for r in results}
    if any(p is not None and (p < -50 or p > 150) for p in positions.values()):
        ok = False
        print(f"  T16 position out of clamp: {positions}")
    if any(r["value"] == 245000 for r in results):
        ok = False
        print("  T16 raw 245000 still present in analysed results")
    # Spot-check the other positions against the built-in ranges.
    expect_pos = {
        "Fasting Blood Glucose": (104 - 70) / (99 - 70) * 100,   # 117.2 (Slightly High, just outside)
        "LDL Cholesterol": 138.0,                                 # 38% over -> clamped to 138
        "Total Cholesterol": 106.0,
        "HbA1c": (5.8 - 4.0) / (5.6 - 4.0) * 100,                # 112.5
        "Vitamin D": (15 - 20) / (100 - 20) * 100,               # -6.25
    }
    for name, want in expect_pos.items():
        got = positions[name]
        if got is None or abs(got - want) > 0.5:
            ok = False
            print(f"  T16 position {name} = {got}, want {want:.1f}")
    # A parameter with no built-in range has no position (never plotted).
    if position_in_range({"parameter": "Unknown Test", "value": 5, "unit": ""}) is not None:
        ok = False
        print("  T16 unknown parameter should have no position")
    print(f"[{'PASS' if ok else 'FAIL'}] T16 position-in-range chart data (platelet ~32%, raw 245000 never plotted)")
    all_ok &= ok

    # ---- T17: qualitative-reference visibility ----
    # Old saved rows may lack "reference" entirely — the real reference
    # must still appear everywhere (from the QUALITATIVE table).
    older = {"label": "Report 1", "created_at": "2026-12-01 10:00:00",
             "results": [{"parameter": "Hemoglobin", "value": 14.0, "unit": "g/dL",
                          "status": "Normal", "reference_range": "12–17.5 g/dL"}],
             "qualitative": [
                 {"parameter": "Urine Glucose", "value_text": "+1", "status": "Present"},
                 {"parameter": "Urine Nitrites", "value_text": "Positive", "status": "Present"},
                 {"parameter": "Urobilinogen", "value_text": "Normal", "status": "Normal"},
             ]}
    newer = {"label": "Report 2", "created_at": "2026-12-05 10:00:00",
             "results": [{"parameter": "Hemoglobin", "value": 13.5, "unit": "g/dL",
                          "status": "Normal", "reference_range": "12–17.5 g/dL"}],
             "qualitative": [
                 {"parameter": "Urine Glucose", "value_text": "Absent", "status": "Normal"},
                 {"parameter": "Urine Nitrites", "value_text": "Negative", "status": "Normal"},
                 {"parameter": "Urobilinogen", "value_text": "Normal", "status": "Normal"},
             ]}
    ok = True
    # (a) health summary lines carry the reference.
    s = build_health_summary({"name": "Test"}, [older])
    if not any("Urine Glucose: +1 (Present; normally Absent)" in line for line in s["lines"]):
        ok = False
        print(f"  T17a summary lines missing reference: {s['lines']}")
    if not any("Urine Nitrites: Positive (Present; normally Negative)" in line for line in s["lines"]):
        ok = False
        print(f"  T17a nitrites line wrong (reference must be Negative): {s['lines']}")
    if not any("Urobilinogen: Normal (Normal; normally Normal)" in line for line in s["lines"]):
        ok = False
        print(f"  T17a urobilinogen line wrong: {s['lines']}")
    # (d) dashboard flagged list entries carry the reference.
    flagged = {f["parameter"]: f for f in s["flagged"]}
    if flagged.get("Urine Glucose", {}).get("reference") != "Absent":
        ok = False
        print(f"  T17d flagged list missing reference: {s['flagged']}")
    # (b) compare rows carry the reference.
    comp = compare_reports(older, newer)
    qrefs = {r["parameter"]: r.get("reference") for r in comp["qual_rows"]}
    if qrefs.get("Urine Glucose") != "Absent" or qrefs.get("Urine Nitrites") != "Negative":
        ok = False
        print(f"  T17b compare qual rows missing reference: {qrefs}")
    # (c) doctor pack text + PDF carry the reference.
    prep = consultation_prep(older["results"], older["label"], qualitative=older["qualitative"])
    if "Urine Glucose: +1 | Present (normally Absent)" not in prep["summary"]:
        ok = False
        print(f"  T17c doctor pack text missing reference: {prep['summary']}")
    pack_pdf = create_doctor_pack_pdf({"name": "Test"}, [older], prep["summary"], prep["questions"])
    pack_text = extract_text(pack_pdf, "doctor_pack.pdf")
    if "Urine Glucose" not in pack_text or "Absent" not in pack_text:
        ok = False
        print(f"  T17c doctor pack PDF missing finding/reference: {pack_text[:300]!r}")
    # The main PDF also shows the reference for qualitative findings.
    pdf = create_pdf_report({"label": "Report 1", "parameters": analyze_parameters(
        extract_parameters("Hemoglobin 14.0 g/dL")),
        "qualitative": extract_qualitative_findings("Urine Glucose +1\nUrine Nitrites Positive")})
    pdf_text = extract_text(pdf, "report.pdf")
    if "Urine Glucose" not in pdf_text or "Absent" not in pdf_text:
        ok = False
        print(f"  T17 main PDF missing finding/reference: {pdf_text[:300]!r}")
    # qualitative_reference() itself: every known finding has a real one.
    for name in ("Urine Glucose", "Urine Ketone Bodies", "Urine Protein", "Urine Blood",
                 "Urine Leukocytes", "Urine Nitrites", "Urine Bilirubin", "Urobilinogen"):
        if qualitative_reference(name) not in ("Absent", "Negative", "Normal"):
            ok = False
            print(f"  T17 qualitative_reference({name!r}) = {qualitative_reference(name)!r}")
    # The parser always stores the reference on extracted findings.
    for q in extract_qualitative_findings("Urine Glucose +1\nUrine Nitrites Positive\nUrobilinogen Normal"):
        if not q.get("reference"):
            ok = False
            print(f"  T17 parsed finding without reference: {q}")
    print(f"[{'PASS' if ok else 'FAIL'}] T17 qualitative reference visible in summary / compare / doctor pack / PDF")
    all_ok &= ok

    # ---- T18: compare trends with Slightly statuses ----
    def _rep(param, value, status):
        return {"parameter": param, "value": value, "unit": "mg/dL",
                "status": status, "reference_range": "70–99 mg/dL"}
    ok = True
    comp = compare_reports(
        {"label": "A", "created_at": "2026-12-01 10:00:00",
         "results": [_rep("Fasting Blood Glucose", 90, "Normal")], "qualitative": []},
        {"label": "B", "created_at": "2026-12-05 10:00:00",
         "results": [_rep("Fasting Blood Glucose", 104, "Slightly High")], "qualitative": []})
    if comp["rows"][0]["trend"] != "Worsened":
        ok = False
        print(f"  T18 Normal -> Slightly High trend = {comp['rows'][0]['trend']!r}, want 'Worsened'")
    comp = compare_reports(
        {"label": "A", "created_at": "2026-12-01 10:00:00",
         "results": [_rep("Fasting Blood Glucose", 104, "Slightly High")], "qualitative": []},
        {"label": "B", "created_at": "2026-12-05 10:00:00",
         "results": [_rep("Fasting Blood Glucose", 90, "Normal")], "qualitative": []})
    if comp["rows"][0]["trend"] != "Improved":
        ok = False
        print(f"  T18 Slightly High -> Normal trend = {comp['rows'][0]['trend']!r}, want 'Improved'")
    # Slightly High -> Slightly High, moving closer to the range: Improved.
    comp = compare_reports(
        {"label": "A", "created_at": "2026-12-01 10:00:00",
         "results": [_rep("Fasting Blood Glucose", 115, "Slightly High")], "qualitative": []},
        {"label": "B", "created_at": "2026-12-05 10:00:00",
         "results": [_rep("Fasting Blood Glucose", 104, "Slightly High")], "qualitative": []})
    if comp["rows"][0]["trend"] != "Improved":
        ok = False
        print(f"  T18 Slightly High 115 -> 104 trend = {comp['rows'][0]['trend']!r}, want 'Improved'")
    print(f"[{'PASS' if ok else 'FAIL'}] T18 compare trends with Slightly statuses")
    all_ok &= ok

    # ---- T20: bare "cholesterol" alias must not claim an LDL/HDL row ----
    # (found while building the Pro 6 synthetic report: with LDL listed
    # before Total Cholesterol, Total Cholesterol wrongly read 138.)
    ok = True
    res = _analysed("LDL Cholesterol 138 mg/dL 0 - 100\nTotal Cholesterol 212 mg/dL 0 - 200\n"
                    "HDL Cholesterol 45 mg/dL 40 - 100")
    by_name = {r["parameter"]: r for r in res}
    if by_name.get("Total Cholesterol", {}).get("value") != 212.0:
        ok = False
        print(f"  T20 Total Cholesterol = {by_name.get('Total Cholesterol')}, want 212")
    if by_name.get("LDL Cholesterol", {}).get("value") != 138.0:
        ok = False
        print(f"  T20 LDL Cholesterol = {by_name.get('LDL Cholesterol')}, want 138")
    if by_name.get("HDL Cholesterol", {}).get("value") != 45.0:
        ok = False
        print(f"  T20 HDL Cholesterol = {by_name.get('HDL Cholesterol')}, want 45")
    print(f"[{'PASS' if ok else 'FAIL'}] T20 cholesterol alias does not claim LDL/HDL rows")
    all_ok &= ok

    # ---- T19: gauge bar colours follow severity ----
    ok = True
    colour = {"High": "#ff4d6d", "Low": "#ff4d6d",
              "Slightly High": "#f59e0b", "Slightly Low": "#f59e0b", "Normal": "#2ee6a6"}
    for status, want in colour.items():
        fig = gauge_figure({"parameter": "Fasting Blood Glucose", "value": 104,
                            "unit": "mg/dL", "status": status})
        got = fig.data[0].gauge.bar.color if fig is not None else None
        if got != want:
            ok = False
            print(f"  T19 gauge bar for {status}: {got}, want {want}")
    print(f"[{'PASS' if ok else 'FAIL'}] T19 gauge bar colours by severity")
    all_ok &= ok

    print("ALL PASS" if all_ok else "FAILURES PRESENT")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
