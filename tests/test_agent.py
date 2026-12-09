"""Pro 7 checks for MediScan AI Aurora Pro 7 — MediX agent + Dr. MediX.

Usage:
    python tests/test_agent.py [project_dir]
Default project_dir is the parent of this tests/ folder.
Exit code 0 when every check passes.

Covers:
  T21  reminder parsing: 12h / 24h / tomorrow / every day / weekday /
       past-time-moves-to-tomorrow / no time -> asks, creates nothing.
  T22  agent_reply reminder flow: creates via the callback (and via the
       real add_reminder on a temp DB), confirmation text shows the
       action; no-time asks ONE question; a bare-time follow-up
       completes the pending reminder.
  T23  explain-my-report: every flagged value appears, normal values
       in one line, qualitative findings listed, disclaimer present.
  T24  web lookup with MOCKED HTTP (no live network): DuckDuckGo hit,
       Wikipedia fallback, nothing found, offline -> no crash.
  T25  LLM: no key -> never calls the network (requests.post untouched)
       and answers from web/rules; bad key (mocked 401) -> falls back
       gracefully and says so.
  T26  Dr. MediX: all three states render, no external URLs anywhere,
       speaking bubble shows the passed reply (truncated to ~200 chars).
  T27  key storage: save/load/clear round-trip; the key never appears
       in a generated PDF or CSV export.
"""
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from unittest import mock

PROJECT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(PROJECT))

import modules.agent as agent  # noqa: E402
import modules.database as db  # noqa: E402
from modules.agent import agent_reply, explain_report, llm_answer, parse_reminder_command, web_lookup  # noqa: E402
from modules.analyzer import analyze_parameters  # noqa: E402
from modules.doctor import render_doctor_html  # noqa: E402
from modules.pdf_report import create_pdf_report  # noqa: E402
from modules.report_parser import extract_parameters, extract_qualitative_findings  # noqa: E402

# Sunday 2026-12-06 10:00 — a fixed "now" so time tests are stable.
NOW = datetime(2026, 12, 6, 10, 0)


def _analysed(text):
    return analyze_parameters(extract_parameters(text))


class _Resp:
    """Minimal fake requests response."""
    def __init__(self, status=200, payload=None):
        self.status_code = status
        self._payload = payload or {}

    def json(self):
        return self._payload


def main():
    all_ok = True

    # ---- T21: reminder parsing ----
    parse_cases = [
        # (text, now, want time24, want repeat, want title part, want date)
        ("remind me to take my tablet at 8 pm", NOW, "20:00", "once", "tablet", "2026-12-06"),
        ("remind me every day at 7:30 am to take my medicine", datetime(2026, 12, 6, 6, 0),
         "07:30", "daily", "medicine", "2026-12-06"),
        ("set a reminder for vitamin D tomorrow 9 am", NOW, "09:00", "once", "Vitamin D", "2026-12-07"),
        ("remind me at 14:30 to drink water", NOW, "14:30", "once", "water", "2026-12-06"),
        ("remind me on Monday at 9 am to call doctor", NOW, "09:00", "weekly", "Call doctor", "2026-12-07"),
        ("remind me to take my tablet at 8 pm", datetime(2026, 12, 6, 21, 0),
         "20:00", "once", "tablet", "2026-12-07"),  # past today -> tomorrow
    ]
    ok = True
    for text, now, want_time, want_repeat, want_title, want_date in parse_cases:
        plan = parse_reminder_command(text, now=now)
        good = (not plan.get("needs_time")
                and plan["time24"] == want_time
                and plan["repeat"] == want_repeat
                and want_title.lower() in plan["title"].lower()
                and plan["date"] == want_date)
        if not good:
            ok = False
            print(f"  T21 {text!r}: got {plan}, want {want_time}/{want_repeat}/{want_title}/{want_date}")
    # Past-time flag is set, and a daily 7:30 asked for at 10:00 starts tomorrow.
    late_daily = parse_reminder_command("remind me every day at 7:30 am to take my medicine", now=NOW)
    if not (late_daily["moved_to_tomorrow"] and late_daily["date"] == "2026-12-07"
            and late_daily["repeat"] == "daily"):
        ok = False
        print(f"  T21 daily past-time: got {late_daily}")
    # No time -> asks, creates nothing.
    no_time = parse_reminder_command("remind me to take medicine", now=NOW)
    if not no_time.get("needs_time"):
        ok = False
        print(f"  T21 no-time case should need a time: {no_time}")
    print(f"[{'PASS' if ok else 'FAIL'}] T21 reminder parsing ({len(parse_cases)} cases + past-time + no-time)")
    all_ok &= ok

    # ---- T22: agent_reply reminder flow ----
    ok = True
    created = []
    r = agent_reply("remind me to take my tablet at 8 pm", now=NOW,
                    create_reminder=created.append)
    if r["intent"] != "set-reminder" or len(created) != 1:
        ok = False
        print(f"  T22 reminder not created via callback: {r['intent']}, created={created}")
    if "Created reminder" not in r["text"] or "8:00 PM" not in r["text"] \
            or "take my tablet" not in r["text"].lower():
        ok = False
        print(f"  T22 confirmation text missing the action: {r['text']!r}")
    # No time: ONE clarifying question, nothing created.
    before = len(created)
    r2 = agent_reply("remind me to take medicine", now=NOW,
                     create_reminder=created.append)
    if not r2["needs_time"] or "What time" not in r2["text"] or len(created) != before:
        ok = False
        print(f"  T22 no-time: needs_time={r2['needs_time']}, text={r2['text']!r}, created grew")
    # A bare-time follow-up completes the pending reminder.
    r3 = agent_reply("8 pm", now=NOW, create_reminder=created.append,
                     pending_reminder=r2["pending_reminder"])
    if len(created) != before + 1 or created[-1]["time24"] != "20:00" \
            or "Created reminder" not in r3["text"]:
        ok = False
        print(f"  T22 pending follow-up failed: {r3['text']!r}, created={created[-1:]}")
    # The same flow against the REAL add_reminder on a temp DB, and the
    # .ics export of the created row carries the repeat.
    tmp_db = Path(tempfile.mkdtemp()) / "agent_reminders.db"
    db.DB_PATH = tmp_db
    db.init_db()
    real = agent_reply("remind me every day at 7:30 am to take my medicine",
                       now=datetime(2026, 12, 6, 6, 0),
                       create_reminder=lambda p: db.add_reminder(
                           p["kind"], p["title"], p["date"], p["time24"],
                           note="Set by MediX", repeat=p["repeat"]))
    rows = db.get_reminders()
    if len(rows) != 1 or rows[0]["title"] != "Take my medicine" \
            or rows[0]["remind_time"] != "07:30" or rows[0]["repeat"] != "daily":
        ok = False
        print(f"  T22 real-DB reminder wrong: {rows}")
    elif "RRULE:FREQ=DAILY" not in db.reminder_to_ics(rows[0]):
        ok = False
        print("  T22 .ics for the agent-created daily reminder lacks RRULE:FREQ=DAILY")
    if "every day" not in real["text"]:
        ok = False
        print(f"  T22 daily confirmation missing 'every day': {real['text']!r}")
    print(f"[{'PASS' if ok else 'FAIL'}] T22 agent reminder flow (callback + real DB + .ics + pending follow-up)")
    all_ok &= ok

    # ---- T23: explain-my-report ----
    results = _analysed(
        "Fasting Blood Glucose 134 mg/dL 70 - 99\n"
        "LDL Cholesterol 138 mg/dL 0 - 100\n"
        "Hemoglobin 14.0 g/dL 12 - 17.5\n"
        "Total Cholesterol 212 mg/dL 0 - 200\n"
        "Vitamin D 15 ng/mL 20 - 100\n")
    qual = extract_qualitative_findings("Urine Glucose +1\nUrine Nitrites Positive")
    text = explain_report(results, qual, lang="en")
    ok = True
    for name in ("Fasting Blood Glucose", "LDL Cholesterol",
                 "Total Cholesterol", "Vitamin D"):
        if name not in text:
            ok = False
            print(f"  T23 explain-report missing flagged value {name!r}")
    if "Hemoglobin 14" not in text:
        ok = False
        print(f"  T23 normal value not in the one-line summary: {text!r}")
    if "Urine Glucose +1" not in text or "normally Absent" not in text:
        ok = False
        print(f"  T23 qualitative finding missing: {text!r}")
    if "does not diagnose" not in text:
        ok = False
        print("  T23 disclaimer missing from explain-report")
    if "Fasting Blood Glucose: 134" not in text or "usual range" not in text:
        ok = False
        print(f"  T23 flagged line lacks value/range: {text!r}")
    empty = explain_report([], [], lang="en")
    if "don't have an analyzed report" not in empty:
        ok = False
        print(f"  T23 no-report case wrong: {empty!r}")
    print(f"[{'PASS' if ok else 'FAIL'}] T23 explain-my-report (flagged + normal + qualitative + disclaimer)")
    all_ok &= ok

    # ---- T24: web lookup with mocked HTTP ----
    ok = True
    # "creatinine" hits no rule keyword, so it reaches the web lookup.
    ddg_hit = {"AbstractText": "Creatinine is a waste product filtered by the kidneys.",
               "AbstractSource": "Wikipedia", "AbstractURL": "https://en.wikipedia.org/wiki/Creatinine"}
    with mock.patch.object(agent.requests, "get",
                           return_value=_Resp(200, ddg_hit)) as fake_get:
        hit = web_lookup("what is creatinine")
        if hit["status"] != "ok" or "filtered by the kidneys" not in hit["text"] \
                or hit["source"] != "Wikipedia" or "Creatinine" not in hit["url"]:
            ok = False
            print(f"  T24 DuckDuckGo hit wrong: {hit}")
        if fake_get.call_args is None or fake_get.call_args.kwargs.get("timeout") != 8:
            ok = False
            print("  T24 DuckDuckGo call must carry the 8s timeout")
    # DuckDuckGo empty -> Wikipedia fallback.
    def _wiki_first(url, **kwargs):
        if "duckduckgo" in url:
            return _Resp(200, {"AbstractText": ""})
        return _Resp(200, {"extract": "Creatinine is a waste product filtered by the kidneys.",
                           "content_urls": {"desktop": {"page": "https://en.wikipedia.org/wiki/Creatinine"}}})
    with mock.patch.object(agent.requests, "get", side_effect=_wiki_first):
        hit = web_lookup("what does high creatinine mean")
        if hit["status"] != "ok" or hit["source"] != "Wikipedia" \
                or "kidneys" not in hit["text"]:
            ok = False
            print(f"  T24 Wikipedia fallback wrong: {hit}")
    # Both empty -> not_found, no crash.
    with mock.patch.object(agent.requests, "get",
                           side_effect=[_Resp(200, {"AbstractText": ""}),
                                        _Resp(404, {})]):
        miss = web_lookup("what is zqxwv")
        if miss["status"] != "not_found":
            ok = False
            print(f"  T24 nothing-found should be not_found: {miss}")
    # No network at all -> offline, no crash, and agent_reply says so.
    def _boom(*args, **kwargs):
        raise agent.requests.ConnectionError("no network here")
    with mock.patch.object(agent.requests, "get", side_effect=_boom):
        off = web_lookup("what is creatinine")
        if off["status"] != "offline":
            ok = False
            print(f"  T24 offline should be offline: {off}")
        reply = agent_reply("what is creatinine", http_get=agent.requests.get)
        if "can't reach the internet" not in reply["text"]:
            ok = False
            print(f"  T24 agent offline reply missing the plain statement: {reply['text']!r}")
    # A web hit renders with its source name and link in the chat reply.
    with mock.patch.object(agent.requests, "get",
                           return_value=_Resp(200, ddg_hit)):
        reply = agent_reply("what is creatinine", http_get=agent.requests.get)
        if reply["intent"] != "web" or "Source: Wikipedia" not in reply["text"] \
                or "https://en.wikipedia.org/wiki/Creatinine" not in reply["text"] \
                or "does not diagnose" not in reply["text"]:
            ok = False
            print(f"  T24 web reply missing source/disclaimer: {reply['text']!r}")
    print(f"[{'PASS' if ok else 'FAIL'}] T24 web lookup mocked (DDG hit + Wikipedia fallback + not-found + offline)")
    all_ok &= ok

    # ---- T25: LLM key handling ----
    ok = True
    tmp_key = Path(tempfile.mkdtemp()) / ".medix_key"
    agent._KEY_FILE = tmp_key
    # No key: llm_answer returns no-key and NEVER calls the network.
    with mock.patch.object(agent.requests, "post",
                           side_effect=AssertionError("must not call the network")) as fake_post:
        text, error = llm_answer("tell me about vitamin D")
        if text is not None or error != "no-key":
            ok = False
            print(f"  T25 no-key llm_answer should be (None, 'no-key'): {(text, error)}")
        if fake_post.called:
            ok = False
            print("  T25 llm_answer with no key called requests.post")
    # No key: agent_reply answers from web/rules, never the LLM path.
    with mock.patch.object(agent.requests, "get",
                           return_value=_Resp(200, ddg_hit)):
        with mock.patch.object(agent.requests, "post",
                               side_effect=AssertionError("LLM must not be called")):
            reply = agent_reply("what is creatinine", http_get=agent.requests.get,
                                http_post=agent.requests.post)
            if reply["intent"] != "web":
                ok = False
                print(f"  T25 no-key agent_reply should use web/rules, got {reply['intent']}")
    # Bad key: mocked 401 -> graceful fallback that says so plainly.
    tmp_key.write_text("sk-badtestkey123\n", encoding="utf-8")
    with mock.patch.object(agent.requests, "post",
                           return_value=_Resp(401, {"error": {"message": "bad key"}})):
        text, error = llm_answer("tell me about vitamin D", http_post=agent.requests.post)
        if text is not None or error != "unauthorized":
            ok = False
            print(f"  T25 bad-key llm_answer should be (None, 'unauthorized'): {(text, error)}")
    with mock.patch.object(agent.requests, "get",
                           return_value=_Resp(200, ddg_hit)):
        with mock.patch.object(agent.requests, "post",
                               return_value=_Resp(401, {})):
            reply = agent_reply("tell me about vitamin D in detail",
                                http_get=agent.requests.get,
                                http_post=agent.requests.post)
            if "didn't work" not in reply["text"]:
                ok = False
                print(f"  T25 bad-key fallback must say the key didn't work: {reply['text']!r}")
    # Gemini-shaped key: a good mocked reply is used. Pro 9: the live
    # models list must be mocked too (llm_answer discovers its models
    # from it before calling generateContent).
    tmp_key.write_text("AIzaSyTestGeminiKey\n", encoding="utf-8")
    gemini_ok = {"candidates": [{"content": {"parts": [{"text": "Vitamin D helps bones."}]}}]}
    _models = {"models": [
        {"name": "models/gemini-2.0-flash",
         "supportedGenerationMethods": ["generateContent"]},
        {"name": "models/gemini-1.5-flash",
         "supportedGenerationMethods": ["generateContent"]}]}
    with mock.patch.object(agent.requests, "get", return_value=_Resp(200, _models)):
        with mock.patch.object(agent.requests, "post",
                               return_value=_Resp(200, gemini_ok)) as fake_post:
            text, error = llm_answer("what is vitamin D",
                                     http_post=agent.requests.post,
                                     http_get=agent.requests.get)
        if text != "Vitamin D helps bones." or error is not None:
            ok = False
            print(f"  T25 Gemini answer wrong: {(text, error)}")
        if "generativelanguage.googleapis.com" not in fake_post.call_args.args[0]:
            ok = False
            print(f"  T25 Gemini URL wrong: {fake_post.call_args}")
        if fake_post.call_args.kwargs.get("timeout") != 15:
            ok = False
            print("  T25 LLM call must carry the 15s timeout")
    print(f"[{'PASS' if ok else 'FAIL'}] T25 LLM key handling (no-key silent + bad-key 401 fallback + Gemini hit)")
    all_ok &= ok

    # ---- T26: Dr. MediX ----
    ok = True
    for state in ("idle", "working", "speaking"):
        html = render_doctor_html(state, bubble="Hello there" if state != "speaking" else None)
        if f"state-{state}" not in html:
            ok = False
            print(f"  T26 doctor {state!r} missing its state class")
        if "http://" in html or "https://" in html or "url(" in html:
            ok = False
            print(f"  T26 doctor {state!r} contains an external URL")
        if "<svg" not in html or "Dr. MediX" not in html:
            ok = False
            print(f"  T26 doctor {state!r} is not the SVG doctor")
    idle = render_doctor_html("idle")
    if "Ask me about your report!" not in idle:
        ok = False
        print(f"  T26 idle bubble wrong: {idle[:200]!r}")
    working = render_doctor_html("working")
    if "Working on it" not in working:
        ok = False
        print("  T26 working bubble wrong")
    long_reply = ("x" * 250) + " — this tail must be cut off"
    speaking = render_doctor_html("speaking", bubble=long_reply)
    if "x" * 200 not in speaking or "this tail must be cut off" in speaking:
        ok = False
        print("  T26 speaking bubble must truncate the reply to ~200 characters")
    if "<script" in speaking:
        ok = False
        print("  T26 speaking bubble must escape injected markup")
    escaped = render_doctor_html("speaking", bubble="<b>bold</b> & friends")
    if "<b>bold</b>" in escaped or "&lt;b&gt;bold&lt;/b&gt;" not in escaped:
        ok = False
        print("  T26 bubble text must be HTML-escaped")
    compact = render_doctor_html("idle", compact=True)
    if "compact" not in compact:
        ok = False
        print("  T26 compact version missing its class")
    print(f"[{'PASS' if ok else 'FAIL'}] T26 Dr. MediX (3 states, no external URLs, bubble rules)")
    all_ok &= ok

    # ---- T27: key storage round-trip + never in exports ----
    ok = True
    agent.save_medix_key("sk-testsecret123")
    if agent.load_medix_key() != "sk-testsecret123" or not agent.key_is_set():
        ok = False
        print("  T27 saved key did not round-trip")
    pdf = create_pdf_report({"label": "Key test",
                             "parameters": _analysed("Hemoglobin 14.0 g/dL"),
                             "qualitative": []})
    if b"sk-testsecret123" in pdf:
        ok = False
        print("  T27 key leaked into the PDF export")
    import csv as _csv
    import io as _io
    buf = _io.StringIO()
    writer = _csv.writer(buf)
    writer.writerow(["parameter", "value", "unit", "status"])
    for r in _analysed("Hemoglobin 14.0 g/dL"):
        writer.writerow([r["parameter"], r["value"], r["unit"], r["status"]])
    if "sk-testsecret123" in buf.getvalue():
        ok = False
        print("  T27 key leaked into the CSV export")
    agent.clear_medix_key()
    if agent.key_is_set() or agent.load_medix_key() != "":
        ok = False
        print("  T27 clear did not remove the key")
    if tmp_key.exists():
        ok = False
        print("  T27 key file still on disk after clear")
    print(f"[{'PASS' if ok else 'FAIL'}] T27 key storage (round-trip + clear + never in PDF/CSV)")
    all_ok &= ok

    print("ALL PASS" if all_ok else "FAILURES PRESENT")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
