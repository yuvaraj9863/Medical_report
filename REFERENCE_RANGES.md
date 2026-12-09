# MediScan AI — Built-in Reference Ranges (Aurora Pro 6)

## Severity: how far outside the range? (added Pro 6, 6 Dec 2026)

A value outside its built-in range is not just "High" or "Low" — how
far out it is matters. The app uses a **20% rule**:

| Status | Meaning | Colour |
|---|---|---|
| Normal | Inside the range | Green (#2ee6a6) |
| Slightly High | Above the high end by **≤ 20% of the high end** | Amber (#f59e0b) |
| High | Above the high end by **> 20% of the high end** | Red (#ff4d6d) |
| Slightly Low | Below the low end by **≤ 20% of the low end** | Amber (#f59e0b) |
| Low | Below the low end by **> 20% of the low end** | Red (#ff4d6d) |

Exactly at the 20% boundary counts as Slightly. When the low end is 0
there is no low-side deviation to measure, so a value below 0 (not a
real lab value) is simply Low. Slightly High / Slightly Low count as
**flagged for review**, exactly like High / Low.

Worked examples (from the user's own report, 6 Dec 2026):

| Test | Value | Range | Deviation | Status |
|---|---|---|---|---|
| Fasting Blood Glucose | 104 mg/dL | 70–99 | 5% over | Slightly High |
| Total Cholesterol | 212 mg/dL | 0–200 | 6% over | Slightly High |
| HbA1c | 5.8 % | 4–5.6 | 3.6% over | Slightly High |
| LDL Cholesterol | 138 mg/dL | 0–100 | 38% over | High |
| Fasting Blood Glucose | 134 mg/dL | 70–99 | 35% over | High |
| Postprandial Blood Sugar | 198 mg/dL | 0–139 | 42% over | High (prediabetes note kept) |
| Vitamin D | 15 ng/mL | 20–100 | 25% below | Low |
| Hemoglobin | 11 g/dL | 12–17.5 | 8% below | Slightly Low |
| CRP | 12 mg/L | 0–10 | exactly 20% over | Slightly High (boundary) |

The severity is applied everywhere a status appears: the results
table, metric cards, Plotly gauges, the 3D organ panel, the PDF
reports, the health summary, compare trends and the dashboard flagged
count. The status words are translated in English, Tamil, Hindi and
Telugu.

## Raw cell counts (fixed Pro 6, 6 Dec 2026)

Indian labs print WBC / Platelet / RBC counts as raw numbers
("Platelet Count 2,45,000 /µL"). The app converts them to its
canonical scale (10^3/uL for WBC and Platelet, 10^6/uL for RBC): a
bare/raw unit ("/uL", "/µL", "cells/uL", "cells/cumm", "/cumm",
"mm3", "ul", or no unit) divides by 1000 (1,000,000 for RBC) only
when the magnitude proves a raw count (value ≥ 1000, or ≥ 1,000,000
for RBC). The printed reference range's low end is the tiebreak for
ambiguous magnitudes — and the printed range is used **only** for
that scale tiebreak; flagging always uses the built-in ranges below.
Lakh / crore / million / thousand units and 10^3 / 10^6 units are
converted as before, and "Platelet 380 10*3/uL" (Tesseract misreading
"10^3" as "10*3") still stays 380, because 380 < 1000.

## Position within reference range (added Pro 6, 6 Dec 2026)

The Visual Analytics chart plots each value's **position inside its
own reference range** — 0 = the low end, 100 = the high end, clamped
to −50..150 for display — with the 0–100 band shaded as the normal
zone. Raw values from different units (mg/dL, %, 10^3/uL) are never
plotted on one axis: a raw platelet count of 245000 used to dwarf
every other bar. A platelet count of 245 inside 150–450 sits at
about 32% — inside the band, Normal.

MediScan AI judges every uploaded value against **its own built-in standard
adult reference ranges** below. It does **not** use the range printed on
your lab report — you upload only the test results, and the app applies
these defaults.

Where male and female ranges differ, one combined adult range covering
both is used (for example Hemoglobin 12–17.5, Creatinine 0.6–1.3, Uric
Acid 3.0–7.0), because the app analyses values without sex. Where sources
differ slightly, the value most commonly quoted by Indian labs is used.

| Test | MediScan default range | Unit |
|---|---|---|
| Hemoglobin | 12–17.5 | g/dL |
| WBC Count | 4.5–11 | 10^3/uL |
| RBC Count | 4.2–6.2 | 10^6/uL |
| Platelet Count | 150–450 | 10^3/uL |
| Fasting Blood Glucose | 70–99 | mg/dL |
| Random Blood Glucose | 70–140 | mg/dL |
| Postprandial Blood Sugar | 0–139 | mg/dL |
| HbA1c | 4–5.6 | % |
| Total Cholesterol | 0–200 | mg/dL |
| HDL Cholesterol | 40 and above | mg/dL |
| LDL Cholesterol | 0–100 | mg/dL |
| Triglycerides | 0–150 | mg/dL |
| Creatinine | 0.6–1.3 | mg/dL |
| Urea | 15–45 | mg/dL |
| Uric Acid | 3–7 | mg/dL |
| ALT (SGPT) | 7–56 | U/L |
| AST (SGOT) | 10–40 | U/L |
| Total Bilirubin | 0.1–1.2 | mg/dL |
| Albumin | 3.5–5 | g/dL |
| Total Protein | 6.4–8.3 | g/dL |
| ALP | 44–147 | U/L |
| Sodium | 135–145 | mEq/L |
| Potassium | 3.5–5 | mEq/L |
| Calcium | 8.5–10.5 | mg/dL |
| Vitamin D | 20–100 | ng/mL |
| Vitamin B12 | 200–900 | pg/mL |
| TSH | 0.4–4 | uIU/mL |
| Neutrophils | 40–60 % **or** 1.5–8.0 | % / 10^3/uL |
| Lymphocytes | 20–40 % **or** 1.0–4.0 | % / 10^3/uL |
| Monocytes | 2–8 % **or** 0.2–0.8 | % / 10^3/uL |
| Eosinophils | 1–4 % **or** 0.0–0.5 | % / 10^3/uL |
| Basophils | 0.5–1 % **or** 0.0–0.2 | % / 10^3/uL |
| MCV | 80–100 | fL |
| MCH | 27–33 | pg |
| MCHC | 32–36 | g/dL |
| RDW | 11.5–14.5 | % |
| Hematocrit | 36–54 | % |
| Free T3 | 2.3–4.2 | pg/mL |
| Free T4 | 0.8–1.8 | ng/dL |
| Total T3 | 80–200 | ng/dL |
| Total T4 | 5–12 | ug/dL |
| Troponin I | 0–0.04 | ng/mL |
| CK-MB | 0–5 | ng/mL |
| BNP | 0–100 | pg/mL |
| CRP | 0–10 | mg/L |
| hs-CRP | 0–3 | mg/L |
| ESR | 0–20 | mm/hr |
| Ferritin | 10–300 | ng/mL |
| Serum Iron | 50–175 | ug/dL |
| TIBC | 250–450 | ug/dL |
| Folate | 2.7–17 | ng/mL |
| Chloride | 98–106 | mEq/L |
| Bicarbonate | 22–26 | mEq/L |
| Phosphorus | 2.5–4.5 | mg/dL |
| Magnesium | 1.7–2.2 mg/dL **or** 1.3–2.1 | mg/dL / mEq/L |
| Direct Bilirubin | 0–0.3 | mg/dL |
| GGT | 5–61 | U/L |
| LDH | 140–280 | U/L |
| BUN | 7–20 | mg/dL |
| VLDL | 5–40 | mg/dL |
| PSA | 0–4 | ng/mL |
| Urine pH | 4.5–8 | — |
| Urine Specific Gravity | 1.005–1.030 | — |

63 numeric tests in total (57 single-form + 6 dual-form: the five CBC
differentials and Magnesium, which are reported in two legitimate forms
and are judged against the range of the form actually printed).

## Postprandial blood sugar — bands (not just a range)

Postprandial (2-hour after meal) glucose is judged in bands taken from
the interpretation table printed on postprandial reports (e.g. the
5 Dec 2026 Sunrise Diagnostics demo report):

| Band | 2-hour post-meal glucose |
|---|---|
| Normal | Under 140 mg/dL |
| Prediabetes (impaired glucose tolerance) | 140–199 mg/dL |
| Diabetes | 200 mg/dL or higher |

The app flags 140+ as outside its 0–139 mg/dL default range (Slightly
High up to 167, High above that, by the 20% rule above), and shows a
note under the results table saying which band the value falls in. A
value of 198 mg/dL is therefore High with a prediabetes-range note;
210 mg/dL is High with a diabetes-range note.

## hs-CRP — risk bands (not just a range)

hs-CRP (high-sensitivity C-reactive protein) is judged in the
cardiovascular risk bands from the American Heart Association:

| Band | hs-CRP |
|---|---|
| Low risk | Under 1.0 mg/L |
| Average risk | 1.0–3.0 mg/L |
| High risk | Over 3.0 mg/L |

The app flags over 3.0 as outside its 0–3.0 mg/L default range
(Slightly High up to 3.6, High above that, by the 20% rule above),
and shows a note under the results table saying which risk band the
value falls in.

## Urine findings (word results, not numbers)

| Finding | Reference | Meaning |
|---|---|---|
| Urine Glucose | Absent | Absent / Nil / Negative / Not detected / Normal → Normal; anything else (Trace, Present, + / ++ / +++, +1 / +2 / +3) → Present |
| Urine Ketone Bodies | Absent | Absent / Nil / Negative / Not detected / Normal → Normal; anything else → Present |
| Urine Protein | Absent | Absent / Nil / Negative / Not detected / Trace / Normal → Normal; anything else (+1, Present …) → Present |
| Urine Blood | Absent | Absent / Nil / Negative / Not detected / Normal → Normal; anything else → Present |
| Urine Leukocytes | Absent | Absent / Nil / Negative / Not detected / Normal → Normal; anything else → Present |
| Urine Nitrites | Negative | Absent / Nil / Negative / Not detected / Normal → Normal; Positive / Present / + → Present |
| Urine Bilirubin | Negative | Absent / Nil / Negative / Not detected / Normal → Normal; anything else → Present |
| Urobilinogen | Normal | Absent / Nil / Negative / Not detected / Normal / Trace → Normal; anything else (+1, Present …) → Present |

These are shown in a separate "Other findings" table, never in the
numeric results table, because they have no numeric value to compare —
but since Pro 4 they **do** count in the analysis: the "Analysis
complete" count, the dashboard "Parameters tracked" and "Flagged for
review" metrics, the AI health summary, report comparison (with an
Improved / Worsened / Unchanged / Changed trend) and the doctor-sharing
pack all include them. A Present finding counts as flagged.

## Sources (researched from the internet, 5 Dec 2026)

- **MedlinePlus** (U.S. National Library of Medicine), Complete Blood Count — https://medlineplus.gov/ency/article/003642.htm — WBC 4,500–11,000/uL; Hemoglobin male 13–18, female 12–16 g/dL; RBC male 4.6–6.2, female 4.2–5.4 million/uL; Platelets 150,000–400,000/uL.
- **Medscape**, "Lab Values, Normal Adult" — https://emedicine.medscape.com/article/2172316-overview — Sodium 136–145 mEq/L; Potassium 3.5–5.0 mEq/L; Calcium 9–10.5 mg/dL; Albumin 3.5–5.5 g/dL; Total protein 6.4–8.3 g/dL; ALT 4–36 U/L; AST 0–35 U/L; ALP 30–120 U/L; Total bilirubin 0.3–1.0 mg/dL; Uric acid male 4–8.5, female 2.7–7.3 mg/dL.
- **StatPearls**, "Adult Lab Normals" — https://www.statpearls.com/AdultLabNormals.html — Sodium 135–145; Potassium 3.5–5 mmol/L; ALT 5–30 U/L; AST 5–30 U/L; ALP 50–100 U/L; Albumin 35–50 g/L.
- **Apollo 24|7** full body check reference guide — https://www.apollo247.com/lab-tests/apollo-full-body-check-advance-i-l-creatinine-serum-c-kolkata — Fasting glucose 70–99; HbA1c <5.7%; Total cholesterol <200; LDL <100; HDL >40 (men) / >50 (women); Triglycerides <150; Creatinine 0.6–1.2; Urea 17–43; ALT <40; AST <40; ALP 44–147; Bilirubin total 0.3–1.2; Albumin 3.5–5.0; Sodium 135–145; Potassium 3.5–5.0; Calcium 8.5–10.5; Uric acid 3.4–7.0.
- **Lupin Diagnostics**, full body checkup ranges — https://www.lupindiagnostics.com/blog/full-body-checkup-test-list-normal-ranges — FBS ≤99; HbA1c <5.7%; LDL <100; HDL >40 (men) / >50 (women); Triglycerides <150; AST 8–33 U/L; ALT 4–36 U/L; Bilirubin total 0.1–1.2 mg/dL; Creatinine male 0.7–1.3, female 0.5–0.95 mg/dL.
- **medicoinfo.org**, "Normal Values of Clinical Biochemistry Parameters" — https://medicoinfo.org/normal-values-of-clinical-biochemistry-parameters/ — Fasting glucose 70–99; HbA1c 4.0–5.6%; Serum urea 15–45 mg/dL; BUN 7–20 mg/dL; Creatinine male 0.7–1.3, female 0.6–1.1 mg/dL; Total cholesterol <200; LDL <100; HDL male >40, female >50; Triglycerides <150.

## Sources added in Pro 4 (researched from the internet, 6 Dec 2026)

- **MedlinePlus**, Complete Blood Count (differential) — https://medlineplus.gov/lab-tests/white-blood-count-wbc/ and https://medlineplus.gov/ency/article/003642.htm — Neutrophils 40–60% (alternative 40–70%); Lymphocytes 20–40%; Monocytes 2–8%; Eosinophils 1–4%; Basophils 0.5–1%; MCV 80–100 fL; MCH 27–33 pg; MCHC 32–36 g/dL; RDW 11.5–14.5%; Hematocrit male 40–54%, female 36–48%. MedlinePlus urinalysis — https://medlineplus.gov/ency/article/003579.htm — urine specific gravity 1.005–1.030; pH 4.5–8.0; protein, glucose, ketones, blood, bilirubin and nitrites negative; urobilinogen 0.2–1.0 mg/dL.
- **Medscape / StatPearls**, "Lab Values, Normal Adult" and "Adult Lab Normals" — https://emedicine.medscape.com/article/2172316-overview and https://www.statpearls.com/AdultLabNormals.html — Free T3 2.3–4.2 pg/mL; Total T3 80–200 ng/dL; Total T4 5.0–12.0 ug/dL; Troponin I 0–0.04 ng/mL; CK-MB 0–5 ng/mL; BNP 0–100 pg/mL; CRP 0–10 mg/L; hs-CRP 0–3.0 mg/L (risk bands <1 low, 1–3 average, >3 high); ESR male <15, female <20 mm/hr; Ferritin male 12–300, female 10–150 ng/mL; Serum iron male 65–175, female 50–170 ug/dL; TIBC 250–450 ug/dL (Medscape quotes 250–310 as an alternative); Folate 2.7–17.0 ng/mL; Chloride 96–106 mEq/L; Bicarbonate 22–26 mEq/L (serum CO2 often quoted 23–29); Phosphorus 2.5–4.5 mg/dL; Magnesium 1.7–2.2 mg/dL; Direct bilirubin 0.0–0.3 mg/dL; GGT male 8–61, female 5–36 U/L; LDH 140–280 U/L (122–222 as an alternative); BUN 7–20 mg/dL; VLDL 5–40 mg/dL; PSA 0–4.0 ng/mL; RDW 11.5–15% (alternative to 11.5–14.5%). Absolute differential counts (neutrophils 1.5–8.0, lymphocytes 1.0–4.0, monocytes 0.2–0.8, eosinophils 0.0–0.5, basophils 0.0–0.2 ×10^3/uL) are from a PMC case-report reference table.
- **Apollo 24|7 / Lupin Diagnostics** (Indian lab references) — Chloride 98–106 mEq/L; Magnesium 1.7–2.2 mg/dL (1.3–2.1 mEq/L); GGT 9–48 U/L (alternative); LDH 122–222 U/L (alternative); VLDL 5–30 mg/dL (alternative); PSA 0–2.5 ng/mL (alternative); Free T3 2.0–4.4 pg/mL (alternative); hs-CRP <1.0 mg/L (alternative); BUN 7–20 mg/dL.

## Please note

These are standard adult ranges for education only. Your laboratory's own
range can differ slightly (different equipment, method, age or sex), and a
borderline flag is a prompt to check with your clinician — not a diagnosis.
MediScan AI does not diagnose, predict disease, or recommend treatment.
