"""Pro 8 checks for MediScan AI Aurora Pro 8 — Gemini key diagnosis
+ "Test key" button + Clear chat.

Usage:
    python tests/test_agent2.py [project_dir]
Default project_dir is the parent of this tests/ folder.
Exit code 0 when every check passes.

Covers:
  T28  LLM error classifier: mocked 401 / 403 / 400 / 429 / 500 /
       timeout / connection error / 200-with-no-answer each map to
       the right error code and a plain, specific message; no message
       ever contains the key.
  T29  Key hygiene: a key saved with trailing spaces/newline or
       wrapped in quotes loads back clean.
  T30  Gemini model fallback: 404 on gemini-2.0-flash -> retries
       gemini-1.5-flash and returns its answer; 404 on both ->
       "model-not-found". The fallback also works through agent_reply.
  T31  "Test key": mocked models-list 200 -> works; 401 -> plain
       reason with no key in it; connection error -> offline message;
       OpenAI sk- key is tested against OpenAI; no key -> plain
       "no key saved" message.
  T32  Clear chat: a state with 2 messages + pending reminder +
       last answer is emptied to the greeting only, and Dr. MediX
       goes back to idle (just_replied False).
"""
import sys
import tempfile
from pathlib import Path
from unittest import mock

PROJECT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(PROJECT))

import requests  # noqa: E402

import modules.agent as agent  # noqa: E402
from modules.agent import (  # noqa: E402
    GREETING, agent_reply, clear_chat_history, llm_answer,
    llm_error_message, test_medix_key,
)


class _Resp:
    """Minimal fake requests response."""
    def __init__(self, status=200, payload=None):
        self.status_code = status
        self._payload = payload or {}

    def json(self):
        return self._payload


_GEMINI_OK = {"candidates": [{"content": {"parts": [{"text": "Vitamin D helps bones."}]}}]}
_DDG_EMPTY = {"AbstractText": "", "AbstractSource": "", "AbstractURL": ""}
# Pro 9: llm_answer now discovers its models from the LIVE models
# list first, so the GET must be mocked too — it returns both flash
# models, each supporting generateContent.
_MODELS_LIST = {"models": [
    {"name": "models/gemini-2.0-flash",
     "supportedGenerationMethods": ["generateContent", "embedContent"]},
    {"name": "models/gemini-1.5-flash",
     "supportedGenerationMethods": ["generateContent"]},
    {"name": "models/text-embedding-004",
     "supportedGenerationMethods": ["embedContent"]},
]}


def _fake_get(url, **kwargs):
    """Route a mocked GET: DuckDuckGo -> empty abstract, the Gemini
    models list -> _MODELS_LIST."""
    if "duckduckgo" in url:
        return _Resp(200, _DDG_EMPTY)
    return _Resp(200, _MODELS_LIST)


def main():
    all_ok = True
    tmp_key = Path(tempfile.mkdtemp()) / ".medix_key"
    agent._KEY_FILE = tmp_key

    # ---- T28: LLM error classifier ----
    ok = True
    tmp_key.write_text("AIzaSyTestGeminiKey\n", encoding="utf-8")
    cases = [
        # (mocked post behaviour, want error code, want words in the message)
        (_Resp(401, {"error": {"message": "bad"}}), "unauthorized", "API restrictions"),
        (_Resp(403, {"error": {"message": "forbidden"}}), "unauthorized", "API restrictions"),
        (_Resp(400, {"error": {"message": "bad request"}}), "bad-request", "spaces or quotes"),
        (_Resp(429, {"error": {"message": "quota"}}), "quota", "limit was reached"),
        (_Resp(500, {"error": {"message": "server error"}}), "request-failed", "did not answer"),
        (_Resp(200, {"candidates": []}), "no-answer", "no text"),
        (_Resp(200, {}), "no-answer", "no text"),
    ]
    for resp, want_error, want_words in cases:
        with mock.patch.object(agent.requests, "get", side_effect=_fake_get):
            with mock.patch.object(agent.requests, "post", return_value=resp):
                text, error = llm_answer("tell me about vitamin D",
                                         http_post=agent.requests.post,
                                         http_get=agent.requests.get)
        if text is not None or error != want_error:
            ok = False
            print(f"  T28 status {resp.status_code} should be (None, {want_error!r}): {(text, error)}")
        msg = llm_error_message(error)
        if want_words not in msg:
            ok = False
            print(f"  T28 {want_error!r} message should mention {want_words!r}: {msg!r}")
        if "AIzaSyTestGeminiKey" in msg or "AIzaSyTestGeminiKey" in str(error):
            ok = False
            print("  T28 the key leaked into an error message")
    for exc, want_error in ((requests.Timeout("timed out"), "timeout"),
                            (requests.ConnectionError("dns fail"), "offline"),
                            (requests.RequestException("weird"), "request-failed")):
        with mock.patch.object(agent.requests, "get", side_effect=_fake_get):
            with mock.patch.object(agent.requests, "post", side_effect=exc):
                text, error = llm_answer("tell me about vitamin D",
                                         http_post=agent.requests.post,
                                         http_get=agent.requests.get)
        if text is not None or error != want_error:
            ok = False
            print(f"  T28 {type(exc).__name__} should be (None, {want_error!r}): {(text, error)}")
        if "timed out" in llm_error_message(error) or "dns fail" in llm_error_message(error):
            ok = False
            print("  T28 a raw exception leaked into a message")
    # The classified reason also reaches the chat reply (not "(request-failed)").
    with mock.patch.object(agent.requests, "get", side_effect=_fake_get):
        with mock.patch.object(agent.requests, "post", return_value=_Resp(401, {})):
            reply = agent_reply("tell me about vitamin D in detail",
                                http_get=agent.requests.get, http_post=agent.requests.post)
    if "(request-failed)" in reply["text"] or "(unauthorized)" in reply["text"]:
        ok = False
        print(f"  T28 chat reply must carry the plain reason, not the code: {reply['text']!r}")
    if "API restrictions" not in reply["text"]:
        ok = False
        print(f"  T28 chat reply must explain the 401: {reply['text']!r}")
    print(f"[{'PASS' if ok else 'FAIL'}] T28 LLM error classifier (401/403/400/429/500/timeout/offline/no-answer)")
    all_ok &= ok

    # ---- T29: key hygiene (whitespace + quotes) ----
    ok = True
    for raw, want in (("  AIzaSyTestKey123 \n", "AIzaSyTestKey123"),
                      ('"AIzaSyTestKey123"', "AIzaSyTestKey123"),
                      ("'sk-testkey123'", "sk-testkey123"),
                      ("AIzaSyTestKey123\n", "AIzaSyTestKey123")):
        agent.save_medix_key(raw)
        got = agent.load_medix_key()
        if got != want:
            ok = False
            print(f"  T29 key {raw!r} should load as {want!r}, got {got!r}")
    agent.clear_medix_key()
    if agent.load_medix_key() != "" or agent.key_is_set():
        ok = False
        print("  T29 clear after hygiene checks did not remove the key")
    print(f"[{'PASS' if ok else 'FAIL'}] T29 key hygiene (trailing space/newline + surrounding quotes stripped)")
    all_ok &= ok

    # ---- T30: Gemini model fallback ----
    ok = True
    tmp_key.write_text("AIzaSyTestGeminiKey\n", encoding="utf-8")
    calls = []
    def _post_404_then_ok(url, **kwargs):
        calls.append(url)
        if len(calls) == 1:
            return _Resp(404, {"error": {"message": "model not found"}})
        return _Resp(200, _GEMINI_OK)
    with mock.patch.object(agent.requests, "get", side_effect=_fake_get):
        with mock.patch.object(agent.requests, "post", side_effect=_post_404_then_ok):
            text, error = llm_answer("what is vitamin D",
                                     http_post=agent.requests.post,
                                     http_get=agent.requests.get)
    if text != "Vitamin D helps bones." or error is not None:
        ok = False
        print(f"  T30 fallback should return the 1.5-flash answer: {(text, error)}")
    if not ("gemini-2.0-flash" in calls[0] and "gemini-1.5-flash" in calls[1]):
        ok = False
        print(f"  T30 should try 2.0-flash then 1.5-flash: {calls}")
    with mock.patch.object(agent.requests, "get", side_effect=_fake_get):
        with mock.patch.object(agent.requests, "post", return_value=_Resp(404, {})):
            text, error = llm_answer("what is vitamin D",
                                     http_post=agent.requests.post,
                                     http_get=agent.requests.get)
    if text is not None or error != "model-not-found":
        ok = False
        print(f"  T30 both models 404 should be (None, 'model-not-found'): {(text, error)}")
    if "model is not available" not in llm_error_message("model-not-found"):
        ok = False
        print("  T30 model-not-found message is wrong")
    # The fallback also works through agent_reply (web lookup finds nothing first).
    calls.clear()
    with mock.patch.object(agent.requests, "get", side_effect=_fake_get):
        with mock.patch.object(agent.requests, "post", side_effect=_post_404_then_ok):
            reply = agent_reply("tell me about vitamin D in detail",
                                http_get=agent.requests.get, http_post=agent.requests.post)
    if reply["intent"] != "llm" or "Vitamin D helps bones." not in reply["text"]:
        ok = False
        print(f"  T30 agent_reply should reach the LLM fallback: {reply}")
    print(f"[{'PASS' if ok else 'FAIL'}] T30 Gemini model fallback (404 -> 1.5-flash; both 404 -> model-not-found)")
    all_ok &= ok

    # ---- T31: "Test key" — Pro 9: a REAL minimal generateContent call,
    # not just the models list (the Pro 8 test-only-list check is what
    # let a key pass while the real call 404'd). ----
    ok = True
    agent.clear_medix_key()
    good, msg = test_medix_key(http_get=agent.requests.get,
                               http_post=agent.requests.post)
    if good or "No key is saved" not in msg:
        ok = False
        print(f"  T31 no key should fail plainly: {(good, msg)}")
    tmp_key.write_text("AIzaSyTestGeminiKey\n", encoding="utf-8")
    # Models list + a real "Say OK" answer -> the key works.
    with mock.patch.object(agent.requests, "get", side_effect=_fake_get) as fake_get:
        with mock.patch.object(agent.requests, "post",
                               return_value=_Resp(200, _GEMINI_OK)) as fake_post:
            good, msg = test_medix_key(http_get=agent.requests.get,
                                       http_post=agent.requests.post)
            if not good or "Key works" not in msg or "Gemini" not in msg:
                ok = False
                print(f"  T31 Gemini real call should report the key works: {(good, msg)}")
            if fake_get.call_args.kwargs.get("timeout") != 10:
                ok = False
                print("  T31 test-key list call must carry the 10s timeout")
            if "generateContent" not in fake_post.call_args.args[0]:
                ok = False
                print(f"  T31 test-key must call generateContent, not just the list: {fake_post.call_args}")
            if "Say OK" not in str(fake_post.call_args.kwargs.get("json", {})):
                ok = False
                print("  T31 test-key must ask a minimal 'Say OK' prompt")
    # The paradox case: models list 200 but generateContent 404s on
    # both models -> must NOT say "works".
    with mock.patch.object(agent.requests, "get", side_effect=_fake_get):
        with mock.patch.object(agent.requests, "post", return_value=_Resp(404, {})):
            good, msg = test_medix_key(http_get=agent.requests.get,
                                       http_post=agent.requests.post)
            if good or "not available" not in msg:
                ok = False
                print(f"  T31 404 on generateContent must fail, not 'works': {(good, msg)}")
    # Models list 200 but NO generateContent model at all -> same.
    with mock.patch.object(agent.requests, "get",
                           return_value=_Resp(200, {"models": []})):
        with mock.patch.object(agent.requests, "post",
                               side_effect=AssertionError("no model to call")):
            good, msg = test_medix_key(http_get=agent.requests.get,
                                       http_post=agent.requests.post)
            if good or "not available" not in msg:
                ok = False
                print(f"  T31 empty live model list must fail, not 'works': {(good, msg)}")
    with mock.patch.object(agent.requests, "get", return_value=_Resp(401, {})):
        good, msg = test_medix_key(http_get=agent.requests.get,
                                   http_post=agent.requests.post)
        if good or "API restrictions" not in msg:
            ok = False
            print(f"  T31 Gemini 401 should explain the rejection: {(good, msg)}")
        if "AIzaSyTestGeminiKey" in msg:
            ok = False
            print("  T31 the key leaked into the test-key message")
    with mock.patch.object(agent.requests, "get", side_effect=requests.ConnectionError("dns fail")):
        good, msg = test_medix_key(http_get=agent.requests.get,
                                   http_post=agent.requests.post)
        if good or "internet connection" not in msg:
            ok = False
            print(f"  T31 connection error should say so plainly: {(good, msg)}")
    tmp_key.write_text("sk-testopenai123\n", encoding="utf-8")
    _openai_ok = {"choices": [{"message": {"content": "OK"}}]}
    with mock.patch.object(agent.requests, "post",
                           return_value=_Resp(200, _openai_ok)) as fake_post:
        good, msg = test_medix_key(http_get=agent.requests.get,
                                   http_post=agent.requests.post)
        if not good or "OpenAI" not in msg:
            ok = False
            print(f"  T31 OpenAI key should be tested with a real call: {(good, msg)}")
        if "api.openai.com" not in fake_post.call_args.args[0]:
            ok = False
            print(f"  T31 OpenAI test URL wrong: {fake_post.call_args}")
    agent.clear_medix_key()
    print(f"[{'PASS' if ok else 'FAIL'}] T31 Test key (real generateContent call + 404 paradox + 401/offline + OpenAI + no key)")
    all_ok &= ok

    # ---- T32: clear chat ----
    ok = True
    state = {
        "medix_messages": [{"role": "user", "content": "remind me to take my tablet at 8 pm"},
                           {"role": "assistant", "content": "Created reminder: Take my tablet"}],
        "medix_pending_reminder": {"title": "Take my tablet"},
        "last_medix_answer": "Created reminder: Take my tablet",
        "last_medix_answer_lang": "te",
        "medix_just_replied": True,
    }
    clear_chat_history(state)
    if state["medix_messages"] != [{"role": "assistant", "content": GREETING}]:
        ok = False
        print(f"  T32 history should be the greeting only: {state['medix_messages']}")
    if state["medix_pending_reminder"] is not None or state["last_medix_answer"] != "":
        ok = False
        print("  T32 pending reminder / last answer were not cleared")
    if state["medix_just_replied"]:
        ok = False
        print("  T32 Dr. MediX should go back to idle (just_replied False)")
    if not GREETING.startswith("Hello! I'm MediX"):
        ok = False
        print(f"  T32 greeting changed unexpectedly: {GREETING!r}")
    print(f"[{'PASS' if ok else 'FAIL'}] T32 clear chat (history emptied, greeting left, doctor idle)")
    all_ok &= ok

    print("ALL PASS" if all_ok else "FAILURES PRESENT")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
