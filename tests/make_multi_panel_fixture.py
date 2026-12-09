"""Build the Pro 4 synthetic multi-panel fixture PDF.

One plain-text PDF (reportlab, Helvetica) with at least one test from
every new Pro 4 group, a decimal-comma value, and urine findings that
differ from the user's PPBS PDF (Urine Glucose +1 there, Absent here)
so the compare page shows a qualitative Improved row.

Expected detection (checked by tests/test_app.py):
  38 numeric (5 differentials %, 5 red-cell indices, 4 thyroid,
  6 cardiac/inflammation, 4 iron/vitamins, 4 electrolytes/minerals,
  3 liver, 3 kidney/other, 2 numeric urine, Vitamin D + Hemoglobin)
  flagged High: CRP 12, ESR 35, Ferritin 450
  8 qualitative: Glucose Absent (Normal), Ketones Absent (Normal),
  Protein +1 (Present), Blood Negative, Leukocytes Negative,
  Nitrites Negative, Bilirubin Negative, Urobilinogen Normal
"""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROWS = [
    "SUNRISE DIAGNOSTICS - MULTI PANEL REPORT",
    "Patient: Demo User    Age: 21    Sex: Male    Date: 06-12-2026",
    "",
    "COMPLETE BLOOD COUNT",
    "Neutrophils 55 %",
    "Lymphocytes 30 %",
    "Monocytes 6 %",
    "Eosinophils 2 %",
    "Basophils 1 %",
    "MCV 88 fL",
    "MCH 30 pg",
    "MCHC 34 g/dL",
    "RDW 13.2 %",
    "Hematocrit 42 %",
    "Hemoglobin 13,5 g/dL",
    "",
    "THYROID FUNCTION",
    "Free T3 3.1 pg/mL",
    "Free T4 1.2 ng/dL",
    "Total T3 120 ng/dL",
    "Total T4 8 ug/dL",
    "",
    "CARDIAC / INFLAMMATION",
    "Troponin I <0.04 ng/mL",
    "CK-MB 3 ng/mL",
    "BNP 85 pg/mL",
    "CRP 12 mg/L",
    "hs-CRP 2.0 mg/L",
    "ESR 35 mm/hr",
    "",
    "IRON / VITAMINS",
    "Ferritin 450 ng/mL",
    "Serum Iron 90 ug/dL",
    "TIBC 320 ug/dL",
    "Folate 8 ng/mL",
    "Vitamin D 25,5 ng/mL",
    "",
    "ELECTROLYTES / MINERALS",
    "Chloride 102 mEq/L",
    "Bicarbonate 24 mEq/L",
    "Phosphorus 3.5 mg/dL",
    "Magnesium 1.9 mg/dL",
    "",
    "LIVER / KIDNEY",
    "Direct Bilirubin 0.2 mg/dL",
    "GGT 30 U/L",
    "LDH 200 U/L",
    "BUN 14 mg/dL",
    "VLDL 25 mg/dL",
    "PSA 2.1 ng/mL",
    "",
    "URINE EXAMINATION",
    "Urine pH 6.0",
    "Urine Specific Gravity 1.020",
    "Urine Glucose Absent",
    "Urine Ketone Bodies Absent",
    "Urine Protein +1",
    "Urine Blood Negative",
    "Urine Leukocytes Negative",
    "Urine Nitrites Negative",
    "Urine Bilirubin Negative",
    "Urobilinogen Normal",
]

OUT = Path(__file__).resolve().parent / "fixtures" / "multi_panel_pro4.pdf"


def main():
    c = canvas.Canvas(str(OUT), pagesize=A4)
    y = 800
    for row in ROWS:
        c.drawString(40, y, row)
        y -= 16
        if y < 40:
            c.showPage()
            y = 800
    c.save()
    print(f"Wrote {OUT} ({len(ROWS)} lines)")


if __name__ == "__main__":
    main()
