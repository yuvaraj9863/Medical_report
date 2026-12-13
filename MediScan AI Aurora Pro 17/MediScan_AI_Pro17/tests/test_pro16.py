"""Pro 16 checks for MediScan AI Aurora Pro 16.

Usage:
    python tests/test_pro16.py [project_dir]
Default project_dir is the parent of this tests/ folder.
Exit code 0 when every check passes.

Covers:
  T46  MediX knowledge + Google fetch (13 Dec 2026 request: "give
       all information to mediX. MediX should fetch details from
       Google for all the user demands"). MediX must know the whole
       app and all 63 parameters (ranges from the analyser), answer
       app/range questions instantly, fetch details for EVERY demand
       (Google Custom Search when configured, else DuckDuckGo/
       Wikipedia, else top web page fetched and read), ask Gemini
       with Google Search grounding when a Gemini key is set, and
       never fetch emergency/prescribing demands.
"""
import os
import sys
from pathlib import Path
from unittest import mock

PROJECT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(PROJECT))

from modules import agent  # noqa: E402
from modules.agent import agent_reply, fetch_details, google_fetch, llm_answer  # noqa: E402
from modules.analyzer import DUAL_RANGES, RANGES  # noqa: E402
from modules.medix_knowledge import (  # noqa: E402
    PARAMETER_INFO, app_knowledge_summary, find_parameter,
    knowledge_answer, parameter_answer)


class _Resp:
    def __init__(self, code, payload=None, text=""):
        self.status_code = code
        self._payload = payload or {}
        self.text = text

    def json(self):
        return self._payload


def main():
    all_ok = True
    ok = True

    # Knowledge covers every parameter the analyser knows.
    if set(PARAMETER_INFO) != set(RANGES) | set(DUAL_RANGES):
        ok = False
        print("  T46 parameter knowledge does not cover all 63 parameters")
    summary = app_knowledge_summary()
    for token in ("Analyze Lab Report", "Reminders", "MEDIX_API_KEY",
                  "Creatinine (0.6–1.3 mg/dL)", "Google"):
        if token not in summary:
            ok = False
            print(f"  T46 app knowledge summary missing {token!r}")

    # App question answered instantly, no network.
    r = agent_reply("how do I upload a report?")
    if r["intent"] != "knowledge" or "Analyze Lab Report" not in r["text"]:
        ok = False
        print(f"  T46 app question not answered from knowledge: {r}")
    # Range question: description + range + user's own value.
    r = agent_reply("what is the normal range of creatinine?",
                    latest_results=[{"parameter": "Creatinine", "value": 1.4,
                                     "unit": "mg/dL",
                                     "status": "Slightly High"}])
    if r["intent"] != "knowledge" or "0.6–1.3 mg/dL" not in r["text"] \
            or "1.4" not in r["text"]:
        ok = False
        print(f"  T46 range answer wrong: {r['text']!r}")
    if find_parameter("normal range of sgpt") != "ALT (SGPT)":
        ok = False
        print("  T46 alias sgpt not resolved")

    # Non-question demand fetches: DDG instant empty, Wikipedia 404,
    # DDG HTML top result page fetched and read.
    ddg_html = ('<a class="result__a" href="//duckduckgo.com/l/?uddg='
                'https%3A%2F%2Fexample.org%2Fdengue">Dengue</a>'
                '<a class="result__snippet">Dengue snippet.</a>')
    page_html = ("<html><body><p>Dengue fever is a mosquito-borne viral "
                 "infection common in tropical regions, causing high "
                 "fever, severe headache and joint pain.</p></body></html>")

    def fake_get(url, **kwargs):
        if "api.duckduckgo" in url:
            return _Resp(200, {"AbstractText": ""})
        if "wikipedia" in url:
            return _Resp(404, {})
        if "html.duckduckgo" in url:
            return _Resp(200, text=ddg_html)
        return _Resp(200, text=page_html)

    r = agent_reply("tell me about dengue", http_get=fake_get)
    if r["intent"] != "web" or "mosquito-borne" not in r["text"] \
            or "example.org" not in r["text"]:
        ok = False
        print(f"  T46 demand fetch wrong: {r}")

    # Google Custom Search fetch when configured.
    with mock.patch.dict(os.environ, {"GOOGLE_SEARCH_API_KEY": "k",
                                      "GOOGLE_SEARCH_CX": "cx"}):
        def fake_google(url, **kwargs):
            if "googleapis" not in url:
                raise AssertionError("Google must be tried first")
            return _Resp(200, {"items": [{
                "title": "Diabetes diet",
                "snippet": "Eat fibre-rich foods and limit sugar.",
                "link": "https://example.org/diet"}]})
        fetched = fetch_details("diet for diabetes", http_get=fake_google)
        if fetched["status"] != "ok" or fetched["source"] != "Google" \
                or "fibre-rich" not in fetched["text"]:
            ok = False
            print(f"  T46 Google fetch wrong: {fetched}")
    # Unconfigured Google fetch is a clean None.
    with mock.patch.dict(os.environ, {}, clear=True):
        if google_fetch("anything", http_get=fake_get) is not None:
            ok = False
            print("  T46 unconfigured google_fetch should return None")

    # Gemini answers are fetched from Google: grounding tool in the
    # payload, sources cited from groundingMetadata.
    import tempfile
    tmp_key = Path(tempfile.mkdtemp()) / ".medix_key"
    tmp_key.write_text("AQ.test-key\n", encoding="utf-8")
    old_key_file = agent._KEY_FILE
    agent._KEY_FILE = tmp_key
    try:
        models = {"models": [{"name": "models/gemini-2.0-flash",
                              "supportedGenerationMethods": ["generateContent"]}]}
        grounded = {"candidates": [{
            "content": {"parts": [{"text": "Dengue spreads by mosquitoes."}]},
            "groundingMetadata": {"groundingChunks": [
                {"web": {"title": "WHO", "uri": "https://who.int/dengue"}}]}}]}
        seen = {}

        def fake_post(url, **kwargs):
            seen.update(kwargs.get("json") or {})
            return _Resp(200, grounded)

        with mock.patch.object(agent.requests, "get",
                               return_value=_Resp(200, models)):
            text, error = llm_answer("what is dengue", http_post=fake_post,
                                     http_get=agent.requests.get)
        if error is not None or "mosquitoes" not in (text or "") \
                or "Sources (Google)" not in (text or "") \
                or "who.int" not in (text or ""):
            ok = False
            print(f"  T46 grounded answer wrong: {text!r} {error}")
        if seen.get("tools") != [{"google_search": {}}]:
            ok = False
            print(f"  T46 google_search tool missing from payload: {seen}")
        system_text = seen["system_instruction"]["parts"][0]["text"]
        if "Creatinine (0.6–1.3 mg/dL)" not in system_text:
            ok = False
            print("  T46 app knowledge not in the LLM system prompt")
    finally:
        agent._KEY_FILE = old_key_file

    # Emergency is never fetched, even with a working fetch fake.
    r = agent_reply("I have chest pain", http_get=fake_get)
    if r["intent"] != "rule" or "urgent" not in r["text"]:
        ok = False
        print(f"  T46 emergency must stay a rule reply: {r}")

    print(f"[{'PASS' if ok else 'FAIL'}] T46 MediX knowledge + Google/web fetch for all demands")
    all_ok &= ok

    print("ALL PASS" if all_ok else "FAILURES PRESENT")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
