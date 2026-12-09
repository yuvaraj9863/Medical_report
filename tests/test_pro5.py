"""Pro 5 checks for MediScan AI Aurora Pro 5.

Usage:
    python tests/test_pro5.py [project_dir]
Default project_dir is the parent of this tests/ folder.
Exit code 0 when every check passes.

Covers:
  P1  register -> login OK (local accounts, PBKDF2-hashed passwords)
  P2  wrong password / unknown email rejected, never a crash
  P3  duplicate email rejected
  P4  short password (<6) rejected
  P5  bad email format rejected
  P6  mismatched confirmation rejected
  P7  hashes are salted (same password -> different hashes) and the
      password is never stored in plain text
  P8  per-user isolation: user A's report/reminder/profile invisible to
      user B, visible in Demo mode (user_id=None)
  P9  migration: a Pro 4 database without users/user_id columns keeps
      its old rows and gains the new columns + users table
  P10 health summary in all 4 languages: same line count, same
      parameter count, same flagged count, correct script present
  P11 English summary is byte-identical to the Pro 4 wording
  P12 gauges: one figure per numeric parameter of the 38-param
      multi-panel fixture; empty latest report does not crash
  P13 organ -> parameter mapping: only real links (lungs/brain empty)
  P14 anatomy HTML: organ data + SVG fallback + placeholders; the
      app's JSON injection produces valid data
  P15 doctor-sharing questions stay English
"""
import json
import re
import sqlite3
import sys
import tempfile
from pathlib import Path

PROJECT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(PROJECT))

import modules.database as db  # noqa: E402
from modules.auth import register_user, authenticate, get_user  # noqa: E402
from modules.features import build_health_summary, consultation_prep  # noqa: E402
from modules.gauges import gauge_figure, organ_parameters  # noqa: E402
from modules.document_reader import extract_document  # noqa: E402
from modules.report_parser import extract_parameters, extract_qualitative_findings  # noqa: E402
from modules.analyzer import analyze_parameters  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Two saved reports, for the summary tests (P10/P11).
PROFILE = {"name": "Test Patient", "age": "40", "sex": "Female",
           "blood_group": "O+", "conditions": "", "allergies": "", "doctor": ""}
DETAILS = [
    {"created_at": "2026-12-01 10:00:00", "label": "Report 1", "results": [
        {"parameter": "Fasting Blood Glucose", "value": 110, "unit": "mg/dL",
         "status": "High", "reference_range": "70–99 mg/dL"},
        {"parameter": "Hemoglobin", "value": 14.0, "unit": "g/dL",
         "status": "Normal", "reference_range": "13.0–17.0 g/dL"},
    ], "qualitative": []},
    {"created_at": "2026-12-05 10:00:00", "label": "Report 2", "results": [
        {"parameter": "Fasting Blood Glucose", "value": 134, "unit": "mg/dL",
         "status": "High", "reference_range": "70–99 mg/dL"},
        {"parameter": "Hemoglobin", "value": 13.5, "unit": "g/dL",
         "status": "Normal", "reference_range": "13.0–17.0 g/dL"},
    ], "qualitative": [
        {"parameter": "Urine Protein", "value_text": "+1", "status": "Present",
         "reference": "Absent"},
    ]},
]

EXPECTED_EN_LINES = [
    "Health summary for Test Patient, covering 2 report(s) from 2026-12-01 to 2026-12-05.",
    "Fasting Blood Glucose rose from 110 mg/dL (2026-12-01) to 134 mg/dL (2026-12-05), currently High.",
    "Hemoglobin fell from 14 g/dL (2026-12-01) to 13.5 g/dL (2026-12-05), currently Normal.",
    "Urine Protein: +1 (Present; normally Absent)",
    "2 value(s) are currently flagged for review: Fasting Blood Glucose (High), Urine Protein +1 (Present; normally Absent). Discuss these with a clinician.",
    "This summary is generated from extracted report values only. It does not diagnose, predict disease, or recommend treatment.",
]

# Script ranges used to prove each translation is really in that language.
SCRIPT_RANGES = {
    "ta": (0x0B80, 0x0BFF),   # Tamil
    "hi": (0x0900, 0x097F),   # Devanagari
    "te": (0x0C00, 0x0C7F),   # Telugu
}


def _has_script(text, lang):
    lo, hi = SCRIPT_RANGES[lang]
    return any(lo <= ord(ch) <= hi for ch in text)


def main():
    all_ok = True

    tmp = Path(tempfile.mkdtemp(prefix="mediscan_pro5_"))
    db.DB_PATH = tmp / "test.db"
    db.init_db()

    # ---- P1: register -> login OK ----
    ok1, alice_reg = register_user("Alice", "alice@example.com", "secret123", "secret123")
    alice = authenticate("alice@example.com", "secret123")
    ok = ok1 and alice is not None and alice["name"] == "Alice" and alice["id"] == alice_reg["id"]
    print(f"[{'PASS' if ok else 'FAIL'}] P1 register->login OK (ok={ok1}, user={alice})")
    all_ok &= ok

    # ---- P2: wrong password / unknown email rejected, no crash ----
    ok = authenticate("alice@example.com", "wrongpass") is None
    ok &= authenticate("nobody@example.com", "secret123") is None
    print(f"[{'PASS' if ok else 'FAIL'}] P2 wrong password / unknown email rejected")
    all_ok &= ok

    # ---- P3: duplicate email rejected ----
    ok3, err = register_user("Alice 2", "alice@example.com", "otherpass", "otherpass")
    ok = (not ok3) and err is not None and "already" in err.lower()
    print(f"[{'PASS' if ok else 'FAIL'}] P3 duplicate email rejected ({err!r})")
    all_ok &= ok

    # ---- P4: short password rejected ----
    ok4, err = register_user("Bob", "bob@example.com", "abc", "abc")
    ok = (not ok4) and err is not None and "6" in err
    print(f"[{'PASS' if ok else 'FAIL'}] P4 short password rejected ({err!r})")
    all_ok &= ok

    # ---- P5: bad email rejected ----
    ok5, err = register_user("Bob", "not-an-email", "secret123", "secret123")
    ok = (not ok5) and err is not None and "email" in err.lower()
    print(f"[{'PASS' if ok else 'FAIL'}] P5 bad email rejected ({err!r})")
    all_ok &= ok

    # ---- P6: mismatched confirmation rejected ----
    ok6, err = register_user("Bob", "bob@example.com", "secret123", "different")
    ok = (not ok6) and err is not None and "match" in err.lower()
    print(f"[{'PASS' if ok else 'FAIL'}] P6 mismatched password rejected ({err!r})")
    all_ok &= ok

    # ---- P7: salted hashes, never plain text ----
    ok7, _bob_reg = register_user("Bob", "bob@example.com", "secret123", "secret123")
    bob = authenticate("bob@example.com", "secret123")
    with sqlite3.connect(db.DB_PATH) as conn:
        rows = conn.execute("SELECT email, password_hash, salt FROM users").fetchall()
    by_email = {r[0]: r for r in rows}
    ok = ok7 and bob is not None
    ok &= by_email["alice@example.com"][1] != by_email["bob@example.com"][1]  # same password, different hash
    ok &= by_email["alice@example.com"][2] != by_email["bob@example.com"][2]  # different salts
    ok &= all("secret123" not in str(r) for r in rows)  # password nowhere in plain text
    ok &= all(len(r[1]) == 64 for r in rows)  # sha256 hex digest
    print(f"[{'PASS' if ok else 'FAIL'}] P7 salted PBKDF2 hashes, no plain-text password")
    all_ok &= ok

    # ---- P8: per-user isolation ----
    db.save_analysis("Alice CBC", [
        {"parameter": "Hemoglobin", "value": 14.0, "unit": "g/dL",
         "status": "Normal", "reference_range": "13.0–17.0 g/dL"}],
        user_id=alice["id"])
    db.add_reminder("Medicine", "Alice med", "2026-12-07", "09:00", "",
                    user_id=alice["id"])
    db.save_profile({"name": "Alice", "age": "30", "sex": "Female",
                     "blood_group": "A+", "conditions": "", "allergies": "",
                     "doctor": ""}, user_id=alice["id"])
    db.save_analysis("Bob CBC", [
        {"parameter": "Hemoglobin", "value": 11.0, "unit": "g/dL",
         "status": "Low", "reference_range": "13.0–17.0 g/dL"}],
        user_id=bob["id"])
    a_hist = db.get_history(user_id=alice["id"])
    b_hist = db.get_history(user_id=bob["id"])
    demo_hist = db.get_history()  # Demo mode: everything visible
    a_rem = db.get_reminders(user_id=alice["id"])
    b_rem = db.get_reminders(user_id=bob["id"])
    a_prof = db.get_profile(user_id=alice["id"])
    b_prof = db.get_profile(user_id=bob["id"])
    ok = ([h["label"] for h in a_hist] == ["Alice CBC"]
          and [h["label"] for h in b_hist] == ["Bob CBC"]
          and sorted(h["label"] for h in demo_hist) == ["Alice CBC", "Bob CBC"]
          and [r["title"] for r in a_rem] == ["Alice med"] and b_rem == []
          and a_prof.get("name") == "Alice" and b_prof.get("name") in ("", None))
    print(f"[{'PASS' if ok else 'FAIL'}] P8 isolation: A={ [h['label'] for h in a_hist] } "
          f"B={ [h['label'] for h in b_hist] } demo={ sorted(h['label'] for h in demo_hist) } "
          f"A-rem={ [r['title'] for r in a_rem] } B-rem={ b_rem }")
    all_ok &= ok

    # ---- P9: migration from a Pro 4 database (no users table, no user_id) ----
    # The old schema is copied verbatim from the delivered Pro 4 zip:
    # analyses has results_json + qualitative_json; patient_profile is
    # id CHECK (id = 1) WITH updated_at; reminders has repeat/alarm.
    def _make_old_db(path, with_updated_at=True):
        with sqlite3.connect(path) as conn:
            conn.execute("""CREATE TABLE analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT NOT NULL,
                results_json TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            conn.execute("ALTER TABLE analyses ADD COLUMN qualitative_json TEXT NOT NULL DEFAULT '[]'")
            upd = ", updated_at TEXT DEFAULT CURRENT_TIMESTAMP" if with_updated_at else ""
            conn.execute(f"""CREATE TABLE patient_profile (
                id INTEGER PRIMARY KEY CHECK (id = 1), name TEXT DEFAULT '',
                age TEXT DEFAULT '', sex TEXT DEFAULT '',
                blood_group TEXT DEFAULT '', conditions TEXT DEFAULT '',
                allergies TEXT DEFAULT '', doctor TEXT DEFAULT ''{upd})""")
            conn.execute("""CREATE TABLE reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,
                title TEXT NOT NULL, remind_date TEXT NOT NULL,
                remind_time TEXT NOT NULL DEFAULT '09:00', note TEXT DEFAULT '',
                done INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            conn.execute("ALTER TABLE reminders ADD COLUMN repeat TEXT NOT NULL DEFAULT 'once'")
            conn.execute("ALTER TABLE reminders ADD COLUMN alarm_minutes INTEGER NOT NULL DEFAULT 0")
            conn.execute("INSERT INTO analyses (label, created_at, results_json, qualitative_json) "
                         "VALUES ('Old report', '2026-11-01 09:00:00', '[]', '[]')")
            if with_updated_at:
                conn.execute("INSERT INTO patient_profile VALUES (1, 'Old Name', '51', 'Male', 'B+', '', '', '', '2026-11-01 09:00:00')")
            else:
                conn.execute("INSERT INTO patient_profile VALUES (1, 'Old Name', '51', 'Male', 'B+', '', '', '')")
            conn.execute("INSERT INTO reminders (kind, title, remind_date, remind_time, note, repeat, alarm_minutes, done) "
                         "VALUES ('Medicine', 'Old med', '2026-12-07', '09:00', '', 'once', 0, 0)")
            conn.commit()

    def _check_old_db(path):
        db.DB_PATH = path
        db.init_db()
        old_hist = db.get_history()
        old_prof = db.get_profile()
        old_rem = db.get_reminders()
        with sqlite3.connect(path) as conn:
            cols = {t: [r[1] for r in conn.execute(f"PRAGMA table_info({t})")]
                    for t in ("analyses", "reminders", "patient_profile")}
            tables = [r[0] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")]
        return ([h["label"] for h in old_hist] == ["Old report"]
                and old_prof.get("name") == "Old Name" and old_prof.get("age") == "51"
                and [r["title"] for r in old_rem] == ["Old med"]
                and "user_id" in cols["analyses"] and "user_id" in cols["reminders"]
                and "user_id" in cols["patient_profile"] and "users" in tables)

    old = tmp / "old.db"
    _make_old_db(old, with_updated_at=True)
    ok = _check_old_db(old)
    print(f"[{'PASS' if ok else 'FAIL'}] P9 old Pro 4 schema migrates, rows kept, users/user_id added")
    all_ok &= ok
    # Same again without updated_at (a very old profile table): the
    # migration must still succeed and keep the old row.
    old2 = tmp / "old2.db"
    _make_old_db(old2, with_updated_at=False)
    ok2 = _check_old_db(old2)
    print(f"[{'PASS' if ok2 else 'FAIL'}] P9b old schema without updated_at still migrates, row kept")
    all_ok &= ok2
    # Back to the main test DB for the rest.
    db.DB_PATH = tmp / "test.db"

    # ---- P10: summary in all 4 languages ----
    summaries = {lang: build_health_summary(PROFILE, DETAILS, lang=lang)
                 for lang in ("en", "ta", "hi", "te")}
    base = summaries["en"]
    ok = all(len(s["lines"]) == len(base["lines"]) for s in summaries.values())
    ok &= all(s["total_parameters"] == base["total_parameters"] == 3 for s in summaries.values())
    ok &= all(len(s["flagged"]) == len(base["flagged"]) == 2 for s in summaries.values())
    for lang in ("ta", "hi", "te"):
        joined = "\n".join(summaries[lang]["lines"])
        ok &= _has_script(joined, lang)
        ok &= "Fasting Blood Glucose" in joined  # parameter names stay English
        ok &= "134" in joined  # numbers stay as they are
    print(f"[{'PASS' if ok else 'FAIL'}] P10 summary in 4 languages: "
          f"lines={ {k: len(v['lines']) for k, v in summaries.items()} } "
          f"params={ base['total_parameters'] } flagged={ len(base['flagged']) }")
    if not ok:
        for lang, s in summaries.items():
            print(f"  {lang}: {s['lines']}")
    all_ok &= ok

    # ---- P11: English summary wording (Pro 6: qualitative lines now
    # carry their reference — "Urine Protein: +1 (Present; normally
    # Absent)" — instead of the Pro 4 "latest +1 (date), Present") ----
    ok = summaries["en"]["lines"] == EXPECTED_EN_LINES
    print(f"[{'PASS' if ok else 'FAIL'}] P11 English summary wording (Pro 6, qualitative reference shown)")
    if not ok:
        for got, want in zip(summaries["en"]["lines"], EXPECTED_EN_LINES):
            if got != want:
                print(f"  got : {got!r}\n  want: {want!r}")
    all_ok &= ok

    # ---- P12: gauges for the 38-param fixture + empty state ----
    data = (FIXTURES / "multi_panel_pro4.pdf").read_bytes()
    text, info = extract_document(data, "multi_panel_pro4.pdf")
    results = analyze_parameters(extract_parameters(text))
    figs = [gauge_figure(r) for r in results]
    drawn = [f for f in figs if f is not None]
    ok = len(results) == 38 and len(drawn) == 38
    # Spot-check one gauge: Hemoglobin value + axis cover its range.
    by_name = {r["parameter"]: r for r in results}
    hb_fig = gauge_figure(by_name["Hemoglobin"])
    ok &= hb_fig is not None and hb_fig.data[0].value == by_name["Hemoglobin"]["value"]
    # Empty state: no results -> no figures, no crash; organ map all empty.
    ok &= organ_parameters([]) == {k: [] for k in
                                   ("brain", "thyroid", "heart", "lungs", "liver",
                                    "stomach", "pancreas", "kidneys", "bones", "blood")}
    print(f"[{'PASS' if ok else 'FAIL'}] P12 gauges: {len(drawn)}/{len(results)} figures "
          f"for multi-panel fixture; empty state OK")
    all_ok &= ok

    # ---- P13: organ -> parameter mapping (only real links) ----
    # The fixture has no cholesterol / glucose / kidney rows, so the
    # full mapping is checked against a synthetic results list that
    # covers every organ; the fixture mapping is checked for honesty
    # (only real links, lungs/brain/stomach empty).
    def _r(name, value, unit, status="Normal"):
        return {"parameter": name, "value": value, "unit": unit,
                "status": status, "reference_range": "—"}
    full = [
        _r("Total Cholesterol", 230, "mg/dL", "High"), _r("LDL Cholesterol", 145, "mg/dL", "High"),
        _r("HDL Cholesterol", 45, "mg/dL"), _r("Troponin I", 0.5, "ng/mL", "High"),
        _r("CK-MB", 3, "ng/mL"), _r("BNP", 85, "pg/mL"), _r("CRP", 4, "mg/L"),
        _r("Creatinine", 1.4, "mg/dL", "High"), _r("Urea", 30, "mg/dL"),
        _r("Uric Acid", 5.5, "mg/dL"), _r("BUN", 15, "mg/dL"),
        _r("ALT (SGPT)", 24, "U/L"), _r("AST (SGOT)", 22, "U/L"),
        _r("Total Bilirubin", 0.8, "mg/dL"), _r("Albumin", 4.2, "g/dL"),
        _r("ALP", 80, "U/L"), _r("GGT", 25, "U/L"), _r("LDH", 180, "U/L"),
        _r("Fasting Blood Glucose", 134, "mg/dL", "High"),
        _r("Postprandial Blood Sugar", 198, "mg/dL", "High"), _r("HbA1c", 6.5, "%", "High"),
        _r("Hemoglobin", 14.0, "g/dL"), _r("WBC Count", 7.2, "10^3/uL"),
        _r("RBC Count", 5.0, "10^6/uL"), _r("Platelet Count", 250, "10^3/uL"),
        _r("Free T3", 3.1, "pg/mL"), _r("TSH", 2.0, "uIU/mL"),
        _r("Calcium", 9.5, "mg/dL"), _r("Vitamin D", 30, "ng/mL"),
    ]
    organ_params = organ_parameters(full)
    heart_names = {p["parameter"] for p in organ_params["heart"]}
    kidney_names = {p["parameter"] for p in organ_params["kidneys"]}
    liver_names = {p["parameter"] for p in organ_params["liver"]}
    pancreas_names = {p["parameter"] for p in organ_params["pancreas"]}
    blood_names = {p["parameter"] for p in organ_params["blood"]}
    ok = ({"Total Cholesterol", "LDL Cholesterol", "HDL Cholesterol", "Troponin I",
           "CK-MB", "BNP", "CRP"} <= heart_names
          and {"Creatinine", "Urea", "Uric Acid", "BUN"} <= kidney_names
          and {"ALT (SGPT)", "AST (SGOT)", "Total Bilirubin", "Albumin", "ALP",
               "GGT", "LDH"} <= liver_names
          and {"Fasting Blood Glucose", "Postprandial Blood Sugar", "HbA1c"} <= pancreas_names
          and {"Hemoglobin", "WBC Count", "RBC Count", "Platelet Count"} <= blood_names
          and {"Free T3", "TSH"} <= {p["parameter"] for p in organ_params["thyroid"]}
          and {"Calcium", "Vitamin D"} <= {p["parameter"] for p in organ_params["bones"]}
          and organ_params["lungs"] == [] and organ_params["brain"] == []
          and organ_params["stomach"] == [])
    # Fixture mapping: only real links, no invented ones.
    fix_params = organ_parameters(results)
    ok &= ({"Troponin I", "CK-MB", "BNP", "CRP", "hs-CRP"}
           <= {p["parameter"] for p in fix_params["heart"]}
           and fix_params["lungs"] == [] and fix_params["brain"] == []
           and fix_params["stomach"] == [])
    print(f"[{'PASS' if ok else 'FAIL'}] P13 organ mapping real links only "
          f"(heart={sorted(heart_names)}, lungs/brain/stomach empty)")
    all_ok &= ok

    # ---- P14: anatomy HTML content + JSON injection ----
    html_path = PROJECT / "assets" / "anatomy.html"
    html = html_path.read_text(encoding="utf-8")
    ok = html_path.exists()
    for needle in ("__PARAMS_JSON__", "__HAS_REPORT__", "showFallback",
                   "three.min.js", "showOrgan", "brain", "heart", "kidneys",
                   "No lab test in this app measures this directly",
                   "No report analysed yet"):
        ok &= needle in html
    # The app's injection: placeholders replaced by real JSON, valid to parse.
    payload = json.dumps(organ_params, ensure_ascii=False).replace("</", "<\\/")
    injected = html.replace("__PARAMS_JSON__", payload).replace("__HAS_REPORT__", "true")
    ok &= "__PARAMS_JSON__" not in injected and "__HAS_REPORT__" not in injected
    m = re.search(r"var PARAMS = (.*?);\n", injected, re.S)
    ok &= m is not None and json.loads(m.group(1)) == organ_params
    print(f"[{'PASS' if ok else 'FAIL'}] P14 anatomy.html has organs + SVG fallback + "
          f"placeholders; injected JSON parses ({len(organ_params)} organs)")
    all_ok &= ok

    # ---- P15: doctor-sharing questions stay English ----
    prep = consultation_prep(DETAILS[-1]["results"], DETAILS[-1]["label"],
                             qualitative=DETAILS[-1].get("qualitative", []))
    joined = prep["summary"] + "\n" + "\n".join(prep["questions"])
    ok = all(not _has_script(joined, lang) for lang in ("ta", "hi", "te"))
    ok &= len(prep["questions"]) >= 1
    print(f"[{'PASS' if ok else 'FAIL'}] P15 doctor questions stay English "
          f"({len(prep['questions'])} questions)")
    all_ok &= ok

    print("ALL PASS" if all_ok else "SOME CHECKS FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
