"""Pro 9–11 checks for MediScan AI Aurora — Gemini live-model
discovery + real-call Test key, one language per MediX reply, Tamil /
Hindi / Telugu reminder commands, the nav quick-action crash fix,
and (Pro 11) the Gemini key travelling in the x-goog-api-key header
only, never as a ?key= URL parameter.

Usage:
    python tests/test_agent3.py [project_dir]
Default project_dir is the parent of this tests/ folder.
Exit code 0 when every check passes.

Covers:
  T33  detect_language: Tamil / Hindi / Telugu / English / mixed / empty.
  T34  Single-language replies: a Tamil command gets a Tamil-only
       reply (no English sentence), Hindi gets Hindi-only, Telugu gets
       Telugu-only, English gets English-only; the explain-report
       headings and plain sentences are in the reply language.
  T35  Tamil / Hindi / Telugu reminder parsing (3+ Tamil cases, Hindi,
       Telugu, Tamil numerals, past-time, no-time) + end-to-end: a
       Tamil command through agent_reply creates a real reminder row
       in the database (Demo mode — no login).
  T36  Model-from-list selection: the live models list decides which
       model is called (2.0-flash preferred, then 1.5-flash, then the
       first generateContent model); an empty list or a 401 on the
       list fails cleanly without calling generateContent.
  T37  Test-key-does-a-real-call: models list 200 + generateContent
       200 -> "works"; list 200 + generateContent 404 on both models
       -> model-not-available, NOT "works" (the Pro 8 paradox).
  T38  Nav quick actions (AppTest): clicking "Analyze Lab Report",
       "Patient Dashboard" and "Reminders" on the Overview page
       switches the page with no StreamlitAPIException.
  T39  Gemini key transport (Pro 11): every Gemini call (models list
       GET, generateContent POST from llm_answer and from Test key)
       sends the key ONLY in the x-goog-api-key header — no ?key=
       query parameter and the key never appears in the URL. The
       OpenAI path is unchanged (Bearer header, no x-goog-api-key).
"""
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from unittest import mock

PROJECT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(PROJECT))

import modules.agent as agent  # noqa: E402
import modules.database as db  # noqa: E402
from modules.agent import (  # noqa: E402
    agent_reply, detect_language, explain_report, list_gemini_models,
    llm_answer, parse_reminder_command, test_medix_key,
)
from modules.analyzer import analyze_parameters  # noqa: E402
from modules.report_parser import extract_parameters, extract_qualitative_findings  # noqa: E402

# Sunday 2026-12-06 06:00 — morning, so 8 am commands are in the future.
NOW = datetime(2026, 12, 6, 6, 0)


class _Resp:
    """Minimal fake requests response."""
    def __init__(self, status=200, payload=None):
        self.status_code = status
        self._payload = payload or {}

    def json(self):
        return self._payload


_GEMINI_OK = {"candidates": [{"content": {"parts": [{"text": "OK"}]}}]}


def _models_list(*names):
    return {"models": [
        {"name": f"models/{n}", "supportedGenerationMethods": ["generateContent"]}
        for n in names]}


def main():
    all_ok = True
    tmp_key = Path(tempfile.mkdtemp()) / ".medix_key"
    agent._KEY_FILE = tmp_key

    # ---- T33: detect_language ----
    ok = True
    detect_cases = [
        ("காலை 8 மணிக்கு மாத்திரை எடுக்க நினைவூட்டு", "ta"),
        ("HbA1c என்றால் என்ன", "ta"),
        ("सुबह 8 बजे दवा लेने के लिए याद दिलाओ", "hi"),
        ("मेरी रिपोर्ट समझाओ", "hi"),
        ("ఉదయం 8 గంటలకు మాత్ర వేసుకోవడానికి గుర్తు చేయి", "te"),
        ("నా రిపోర్టు వివరించు", "te"),
        ("remind me to take my tablet at 8 pm", "en"),
        ("what is hemoglobin", "en"),
        ("", "en"),
        ("vitamin D மாத்திரை", "ta"),  # mostly Tamil script wins
    ]
    for text, want in detect_cases:
        got = detect_language(text)
        if got != want:
            ok = False
            print(f"  T33 {text!r}: detect_language -> {got!r}, want {want!r}")
    print(f"[{'PASS' if ok else 'FAIL'}] T33 detect_language (ta/hi/te/en/mixed/empty)")
    all_ok &= ok

    # ---- T34: single-language replies ----
    ok = True
    created = []
    # Tamil reminder confirmation: no Latin letter anywhere in it.
    r = agent_reply("காலை 8 மணிக்கு மாத்திரை எடுக்க நினைவூட்டு", now=NOW,
                    create_reminder=created.append)
    if r.get("lang") != "ta" or r["intent"] != "set-reminder":
        ok = False
        print(f"  T34 Tamil reminder: lang={r.get('lang')}, intent={r['intent']}")
    if re.search(r"[A-Za-z]", r["text"]):
        ok = False
        print(f"  T34 Tamil reply must have no English letters: {r['text']!r}")
    if "நினைவூட்டல் உருவாக்கப்பட்டது" not in r["text"] or "காலை 8:00 மணி" not in r["text"]:
        ok = False
        print(f"  T34 Tamil confirmation text wrong: {r['text']!r}")
    # Tamil no-time: the one clarifying question, Tamil only.
    before = len(created)
    r2 = agent_reply("மாத்திரை எடுக்க நினைவூட்டு", now=NOW,
                     create_reminder=created.append)
    if not r2["needs_time"] or re.search(r"[A-Za-z]", r2["text"]) \
            or "எந்த நேரத்தில்" not in r2["text"] or len(created) != before:
        ok = False
        print(f"  T34 Tamil no-time question wrong: {r2['text']!r}, created grew={len(created) != before}")
    # Hindi confirmation: Devanagari only (no Latin, no Tamil/Telugu script).
    r3 = agent_reply("सुबह 8 बजे दवा लेने के लिए याद दिलाओ", now=NOW,
                     create_reminder=created.append)
    if r3.get("lang") != "hi" or re.search(r"[A-Za-z]", r3["text"]) \
            or re.search(r"[\u0b80-\u0bff\u0c00-\u0c7f]", r3["text"]) \
            or "अनुस्मारक बनाया गया" not in r3["text"]:
        ok = False
        print(f"  T34 Hindi confirmation wrong: lang={r3.get('lang')}, {r3['text']!r}")
    # Telugu confirmation: Telugu script only.
    r4 = agent_reply("ఉదయం 8 గంటలకు మాత్ర వేసుకోవడానికి గుర్తు చేయి", now=NOW,
                     create_reminder=created.append)
    if r4.get("lang") != "te" or re.search(r"[A-Za-z]", r4["text"]) \
            or re.search(r"[\u0b80-\u0bff\u0900-\u097f]", r4["text"]) \
            or "రిమైండర్ సృష్టించబడింది" not in r4["text"]:
        ok = False
        print(f"  T34 Telugu confirmation wrong: lang={r4.get('lang')}, {r4['text']!r}")
    # English confirmation: no Indic script anywhere.
    r5 = agent_reply("remind me to take my tablet at 8 pm", now=NOW,
                     create_reminder=created.append)
    if r5.get("lang") != "en" \
            or re.search(r"[\u0b80-\u0bff\u0900-\u097f\u0c00-\u0c7f]", r5["text"]) \
            or "Created reminder" not in r5["text"]:
        ok = False
        print(f"  T34 English confirmation wrong: lang={r5.get('lang')}, {r5['text']!r}")
    # Explain-my-report in Tamil: headings, plain sentences and the
    # disclaimer are Tamil (lab names and units stay English, by design).
    results = analyze_parameters(extract_parameters(
        "Fasting Blood Glucose 134 mg/dL 70 - 99\n"
        "LDL Cholesterol 138 mg/dL 0 - 100\n"
        "Hemoglobin 14.0 g/dL 12 - 17.5\n"))
    qual = extract_qualitative_findings("Urine Glucose +1")
    text = explain_report(results, qual, lang="ta")
    for want in ("உங்கள் அறிக்கை", "கவனமாகப் பார்க்க வேண்டியவை",
                 "உண்ணாவிரத இரத்த சர்க்கரை", "நோயறிதல் அல்ல",
                 "வழக்கமாக Absent"):
        if want not in text:
            ok = False
            print(f"  T34 Tamil explain-report missing {want!r}: {text!r}")
    if "Here's your report" in text or "Needs a closer look" in text \
            or "does not diagnose" in text:
        ok = False
        print(f"  T34 Tamil explain-report leaked English headings: {text!r}")
    # The LLM-failure note in Tamil: Tamil note + Tamil reason, and the
    # English sentence "The AI key didn't work" must not appear.
    tmp_key.write_text("AIzaSyTestGeminiKey\n", encoding="utf-8")
    with mock.patch.object(agent.requests, "get",
                           return_value=_Resp(200, _models_list("gemini-2.0-flash"))):
        with mock.patch.object(agent.requests, "post", return_value=_Resp(401, {})):
            r6 = agent_reply("வைட்டமின் D பற்றி விரிவாக சொல்லுங்கள்",
                             http_get=agent.requests.get,
                             http_post=agent.requests.post)
    if "The AI key didn't work" in r6["text"] \
            or "AI சாவி வேலை செய்யவில்லை" not in r6["text"] \
            or "Google இந்த சாவியை நிராகரித்தது" not in r6["text"]:
        ok = False
        print(f"  T34 Tamil LLM-failure note wrong: {r6['text']!r}")
    agent.clear_medix_key()
    print(f"[{'PASS' if ok else 'FAIL'}] T34 single-language replies (ta/hi/te/en confirmations + Tamil explain-report + Tamil key-failure note)")
    all_ok &= ok

    # ---- T35: Tamil / Hindi / Telugu reminder parsing + real DB ----
    ok = True
    parse_cases = [
        # (text, now, want time24, want repeat, want title, want date, want kind)
        ("காலை 8 மணிக்கு மாத்திரை எடுக்க நினைவூட்டு", NOW, "08:00", "once", "மாத்திரை", "2026-12-06", "Medicine"),
        ("தினமும் காலை 7:30 மணி மருந்து நினைவூட்டு", NOW, "07:30", "daily", "மருந்து", "2026-12-06", "Medicine"),
        ("நாளை காலை 9 மணி வைட்டமின் டி நினைவூட்டு", NOW, "09:00", "once", "வைட்டமின் டி", "2026-12-07", "Medicine"),
        ("மாலை 8 மணி மாத்திரை நினைவூட்டு", NOW, "20:00", "once", "மாத்திரை", "2026-12-06", "Medicine"),
        ("காலை ௮ மணிக்கு மாத்திரை எடுக்க நினைவூட்டு", NOW, "08:00", "once", "மாத்திரை", "2026-12-06", "Medicine"),  # Tamil numerals
        ("இரவு 9 மணிக்கு மாத்திரை எடுக்க ஞாபகப்படுத்து", NOW, "21:00", "once", "மாத்திரை", "2026-12-06", "Medicine"),
        ("सुबह 8 बजे दवा लेने के लिए याद दिलाओ", NOW, "08:00", "once", "दवा", "2026-12-06", "Medicine"),
        ("हर दिन सुबह 7:30 बजे दवा लेने के लिए याद दिलाओ", NOW, "07:30", "daily", "दवा", "2026-12-06", "Medicine"),
        ("कल सुबह 9 बजे विटामिन डी याद दिलाओ", NOW, "09:00", "once", "विटामिन डी", "2026-12-07", "Medicine"),
        ("ఉదయం 8 గంటలకు మాత్ర వేసుకోవడానికి గుర్తు చేయి", NOW, "08:00", "once", "మాత్ర", "2026-12-06", "Medicine"),
        ("ప్రతిరోజూ ఉదయం 7:30 గంటలకు మందు గుర్తు చేయి", NOW, "07:30", "daily", "మందు", "2026-12-06", "Medicine"),
        ("రేపు ఉదయం 9 గంటలకు విటమిన్ డి గుర్తు చేయి", NOW, "09:00", "once", "విటమిన్ డి", "2026-12-07", "Medicine"),
        ("செவ்வாய் காலை 9 மணி மருத்துவரை சந்திக்க நினைவூட்டு", NOW, "09:00", "weekly", "மருத்துவரை சந்திக்க", "2026-12-08", "Appointment"),
    ]
    for text, now, want_time, want_repeat, want_title, want_date, want_kind in parse_cases:
        plan = parse_reminder_command(text, now=now)
        good = (not plan.get("needs_time")
                and plan["time24"] == want_time
                and plan["repeat"] == want_repeat
                and plan["title"] == want_title
                and plan["date"] == want_date
                and plan["kind"] == want_kind)
        if not good:
            ok = False
            print(f"  T35 {text!r}: got {plan}, want {want_time}/{want_repeat}/{want_title}/{want_date}/{want_kind}")
    # Past-time Tamil: 8 am asked for at 10:00 moves to tomorrow.
    late = parse_reminder_command("காலை 8 மணிக்கு மாத்திரை எடுக்க நினைவூட்டு",
                                  now=datetime(2026, 12, 6, 10, 0))
    if not (late["moved_to_tomorrow"] and late["date"] == "2026-12-07"):
        ok = False
        print(f"  T35 Tamil past-time should move to tomorrow: {late}")
    # No time in Tamil: asks, creates nothing.
    no_time = parse_reminder_command("மாத்திரை எடுக்க நினைவூட்டு", now=NOW)
    if not no_time.get("needs_time"):
        ok = False
        print(f"  T35 Tamil no-time case should need a time: {no_time}")
    # End-to-end: a Tamil command through agent_reply creates a REAL
    # reminder row in the database (Demo mode — no login, user_id None).
    tmp_db = Path(tempfile.mkdtemp()) / "agent3_reminders.db"
    db.DB_PATH = tmp_db
    db.init_db()
    real = agent_reply("காலை 8 மணிக்கு மாத்திரை எடுக்க நினைவூட்டு", now=NOW,
                       create_reminder=lambda p: db.add_reminder(
                           p["kind"], p["title"], p["date"], p["time24"],
                           note="Set by MediX", repeat=p["repeat"]))
    rows = db.get_reminders()
    if len(rows) != 1 or rows[0]["title"] != "மாத்திரை" \
            or rows[0]["remind_time"] != "08:00" or rows[0]["repeat"] != "once" \
            or rows[0]["kind"] != "Medicine":
        ok = False
        print(f"  T35 Tamil end-to-end DB row wrong: {rows}")
    if "நினைவூட்டல் உருவாக்கப்பட்டது" not in real["text"]:
        ok = False
        print(f"  T35 Tamil end-to-end confirmation wrong: {real['text']!r}")
    print(f"[{'PASS' if ok else 'FAIL'}] T35 Tamil/Hindi/Telugu reminder parsing ({len(parse_cases)} cases + past-time + no-time + real-DB end-to-end)")
    all_ok &= ok

    # ---- T36: model-from-list selection ----
    ok = True
    tmp_key.write_text("AIzaSyTestGeminiKey\n", encoding="utf-8")
    calls = []
    def _post_ok(url, **kwargs):
        calls.append(url)
        return _Resp(200, _GEMINI_OK)
    # Both flash models live -> 2.0-flash is tried first.
    with mock.patch.object(agent.requests, "get",
                           return_value=_Resp(200, _models_list("gemini-2.0-flash", "gemini-1.5-flash"))):
        with mock.patch.object(agent.requests, "post", side_effect=_post_ok):
            text, error = llm_answer("say hi", http_post=agent.requests.post,
                                     http_get=agent.requests.get)
    if text != "OK" or error is not None or "gemini-2.0-flash" not in calls[0]:
        ok = False
        print(f"  T36 both flash live should call 2.0-flash first: {(text, error)}, {calls}")
    # Only 1.5-flash live -> it is tried (2.0-flash is never called).
    calls.clear()
    with mock.patch.object(agent.requests, "get",
                           return_value=_Resp(200, _models_list("gemini-1.5-flash", "gemini-2.5-flash"))):
        with mock.patch.object(agent.requests, "post", side_effect=_post_ok):
            text, error = llm_answer("say hi", http_post=agent.requests.post,
                                     http_get=agent.requests.get)
    if text != "OK" or "gemini-1.5-flash" not in calls[0]:
        ok = False
        print(f"  T36 only 1.5-flash live should call 1.5-flash: {(text, error)}, {calls}")
    # Neither preferred model live -> the first live generateContent model.
    calls.clear()
    with mock.patch.object(agent.requests, "get",
                           return_value=_Resp(200, _models_list("gemini-2.5-flash", "gemini-2.0-flash-lite"))):
        with mock.patch.object(agent.requests, "post", side_effect=_post_ok):
            text, error = llm_answer("say hi", http_post=agent.requests.post,
                                     http_get=agent.requests.get)
    if text != "OK" or "gemini-2.5-flash" not in calls[0]:
        ok = False
        print(f"  T36 no preferred model live should call the first live model: {(text, error)}, {calls}")
    # A model that cannot generateContent is not in the list at all.
    models, err = list_gemini_models(http_get=lambda *a, **k: _Resp(200, {
        "models": [
            {"name": "models/text-embedding-004", "supportedGenerationMethods": ["embedContent"]},
            {"name": "models/gemini-2.0-flash", "supportedGenerationMethods": ["generateContent"]},
        ]}))
    if models != ["gemini-2.0-flash"] or err is not None:
        ok = False
        print(f"  T36 embedding-only model must be excluded: {models}, {err}")
    # Empty live list -> clean model-not-found, generateContent never called.
    with mock.patch.object(agent.requests, "get", return_value=_Resp(200, {"models": []})):
        with mock.patch.object(agent.requests, "post",
                               side_effect=AssertionError("must not call generateContent")):
            text, error = llm_answer("say hi", http_post=agent.requests.post,
                                     http_get=agent.requests.get)
    if text is not None or error != "model-not-found":
        ok = False
        print(f"  T36 empty live list should be (None, 'model-not-found'): {(text, error)}")
    # 401 on the list itself -> unauthorized, generateContent never called.
    with mock.patch.object(agent.requests, "get", return_value=_Resp(401, {})):
        with mock.patch.object(agent.requests, "post",
                               side_effect=AssertionError("must not call generateContent")):
            text, error = llm_answer("say hi", http_post=agent.requests.post,
                                     http_get=agent.requests.get)
    if text is not None or error != "unauthorized":
        ok = False
        print(f"  T36 list 401 should be (None, 'unauthorized'): {(text, error)}")
    print(f"[{'PASS' if ok else 'FAIL'}] T36 model-from-list selection (preferred first + first-live + empty list + list 401)")
    all_ok &= ok

    # ---- T37: Test-key-does-a-real-call ----
    ok = True
    # List + a real "Say OK" answer -> works.
    with mock.patch.object(agent.requests, "get",
                           return_value=_Resp(200, _models_list("gemini-2.0-flash"))):
        with mock.patch.object(agent.requests, "post", return_value=_Resp(200, _GEMINI_OK)):
            good, msg = test_medix_key(http_get=agent.requests.get,
                                       http_post=agent.requests.post)
    if not good or "Key works" not in msg:
        ok = False
        print(f"  T37 real generateContent 200 should report works: {(good, msg)}")
    # List 200 but generateContent 404 on the only model -> NOT works.
    with mock.patch.object(agent.requests, "get",
                           return_value=_Resp(200, _models_list("gemini-2.0-flash", "gemini-1.5-flash"))):
        with mock.patch.object(agent.requests, "post", return_value=_Resp(404, {})):
            good, msg = test_medix_key(http_get=agent.requests.get,
                                       http_post=agent.requests.post)
    if good or "not available" not in msg:
        ok = False
        print(f"  T37 generateContent 404 must NOT say works: {(good, msg)}")
    agent.clear_medix_key()
    print(f"[{'PASS' if ok else 'FAIL'}] T37 Test-key-does-a-real-call (200 -> works; 404 -> model-not-available, not works)")
    all_ok &= ok

    # ---- T39: Gemini key in the x-goog-api-key header only (Pro 11) ----
    ok = True
    fake_key = "AIzaSyTestGeminiKey"
    tmp_key.write_text(fake_key + "\n", encoding="utf-8")
    seen = []

    def _get_capture(url, **kwargs):
        seen.append(("GET", url, kwargs))
        return _Resp(200, _models_list("gemini-2.0-flash"))

    def _post_capture(url, **kwargs):
        seen.append(("POST", url, kwargs))
        return _Resp(200, _GEMINI_OK)

    # test_medix_key exercises the models-list GET and the
    # generateContent POST; llm_answer exercises both again.
    good, msg = test_medix_key(http_get=_get_capture, http_post=_post_capture)
    if not good or "Key works" not in msg:
        ok = False
        print(f"  T39 test_medix_key should work with header key: {(good, msg)}")
    text, error = llm_answer("say hi", http_get=_get_capture, http_post=_post_capture)
    if text != "OK" or error is not None:
        ok = False
        print(f"  T39 llm_answer should work with header key: {(text, error)}")
    if len(seen) != 4:  # GET + POST from each of the two calls above
        ok = False
        print(f"  T39 expected 4 captured Gemini calls, saw {len(seen)}: {seen}")
    for method, url, kwargs in seen:
        headers = kwargs.get("headers") or {}
        if headers.get("x-goog-api-key") != fake_key:
            ok = False
            print(f"  T39 {method} {url} missing x-goog-api-key header: {kwargs}")
        if "key" in (kwargs.get("params") or {}):
            ok = False
            print(f"  T39 {method} {url} still sends a ?key= query param: {kwargs}")
        if fake_key in url:
            ok = False
            print(f"  T39 {method} URL contains the key: {url}")
    # OpenAI path unchanged: Bearer header, no x-goog-api-key, no ?key=.
    tmp_key.write_text("sk-test-openai-key\n", encoding="utf-8")
    seen.clear()

    def _post_openai(url, **kwargs):
        seen.append(("POST", url, kwargs))
        return _Resp(200, {"choices": [{"message": {"content": "OK"}}]})

    good, msg = test_medix_key(http_get=_get_capture, http_post=_post_openai)
    if not good or "OpenAI" not in msg:
        ok = False
        print(f"  T39 test_medix_key with OpenAI key should work: {(good, msg)}")
    if len(seen) != 1:
        ok = False
        print(f"  T39 OpenAI test should make exactly 1 call, saw {len(seen)}: {seen}")
    else:
        headers = seen[0][2].get("headers") or {}
        if headers.get("Authorization") != "Bearer sk-test-openai-key":
            ok = False
            print(f"  T39 OpenAI call must use the Bearer header: {seen[0][2]}")
        if "x-goog-api-key" in headers or "key" in (seen[0][2].get("params") or {}):
            ok = False
            print(f"  T39 OpenAI call must not carry a Google key: {seen[0][2]}")
    agent.clear_medix_key()
    print(f"[{'PASS' if ok else 'FAIL'}] T39 Gemini key in x-goog-api-key header only (no ?key=, key never in URL; OpenAI Bearer unchanged)")
    all_ok &= ok

    # ---- T38: nav quick actions (AppTest) ----
    ok = True
    try:
        from streamlit.testing.v1 import AppTest
        app = str(PROJECT / "app.py")
        at = AppTest.from_file(app)
        # Pro 13: every action sits behind the login gate, so the
        # quick actions exist only for a logged-in user.
        at.session_state["current_user"] = {
            "id": 1, "name": "T38 Tester", "email": "t38@example.com"}
        at.run(timeout=90)
        if at.exception:
            raise AssertionError(f"startup exception: {at.exception}")
        # The overview page is the landing page; the quick-action
        # buttons used to crash with StreamlitAPIException (Pro 8).
        at.button(key="qa_analyze").click().run(timeout=90)
        if at.exception:
            ok = False
            print(f"  T38 quick action Analyze raised: {at.exception}")
        elif at.session_state.get("nav_page") != "analyze":
            ok = False
            print(f"  T38 quick action Analyze should switch to analyze, nav_page={at.session_state.get('nav_page')!r}")
        at.sidebar.radio[0].set_value("overview").run(timeout=90)
        at.button(key="qa_dashboard").click().run(timeout=90)
        if at.exception:
            ok = False
            print(f"  T38 quick action Dashboard raised: {at.exception}")
        elif at.session_state.get("nav_page") != "dashboard":
            ok = False
            print(f"  T38 quick action Dashboard should switch to dashboard, nav_page={at.session_state.get('nav_page')!r}")
        at.sidebar.radio[0].set_value("overview").run(timeout=90)
        at.button(key="qa_reminders").click().run(timeout=90)
        if at.exception:
            ok = False
            print(f"  T38 quick action Reminders raised: {at.exception}")
        elif at.session_state.get("nav_page") != "reminders":
            ok = False
            print(f"  T38 quick action Reminders should switch to reminders, nav_page={at.session_state.get('nav_page')!r}")
    except Exception as exc:
        ok = False
        print(f"  T38 AppTest failed: {exc}")
    print(f"[{'PASS' if ok else 'FAIL'}] T38 nav quick actions (Analyze/Dashboard/Reminders switch pages, no StreamlitAPIException)")
    all_ok &= ok

    print("ALL PASS" if all_ok else "FAILURES PRESENT")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
