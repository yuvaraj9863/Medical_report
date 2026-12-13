# MediScan AI — Aurora Pro 17 — Tests run (13 Dec 2026, Python 3.12, Linux)

## What was tested and the results (Pro 17)

Pro 17 restores the Pro 14 Aurora Glass UI exactly (Yuvaraj
preferred it over the Pro 15 professional glass redesign) on top of
Pro 16. Visual-only revert: CSS block, hero/brand/status markup,
login-gate layout and theme config copied back from the Pro 14
tree; no logic touched. tests/test_pro15.py (T45, pinned the
redesign) was removed with the redesign.

**Visual verification:** headless Chromium screenshot of the
overview after registering a throwaway user — aurora hero with 🧬,
SYSTEM ONLINE, radio-dot navigation, gradient quick-action
buttons, all as in Pro 14 (saved as mediscan-pro17-overview.png).

**New test T47** (`tests/test_pro17.py`), PASS: previous-UI tokens
present (Space Grotesk, shimmer, orb, emoji brand), Pro 15 tokens
absent (Inter, centred auth card), theme restored, Pro 16 MediX
knowledge/Google fetch intact, login gate still stops before data.

**Existing suites re-run:** test_agent.py (7), test_agent2.py (5),
test_agent3.py (7), test_pro5.py (16), test_pro6.py (7),
test_pro12.py (3), test_pro13.py (1), test_pro14.py (1),
test_pro16.py (1), test_pro17.py (1) — 49 checks, all exit 0.
run_checks.py / test_app.py still need Tesseract (pre-existing).

---

# MediScan AI — Aurora Pro 16 — Tests run (13 Dec 2026, Python 3.12, Linux)

## What was tested and the results (Pro 16)

Pro 16 implements Yuvaraj's 13 Dec 2026 request: "give all
information to mediX. MediX should fetch details from Google for
all the user demands." Changes: new `modules/medix_knowledge.py`
(app + all-63-parameter knowledge, ranges live from the analyser);
`modules/agent.py` routing (emergency first; knowledge for app/
range questions; owner LLM with full context; fetch for every
remaining demand; knowledge fallback offline), `google_fetch`
(Custom Search API), `fetch_details` chain (Google -> DDG/Wikipedia
-> DDG HTML top page fetched and read), Gemini `google_search`
grounding with cited sources and plain-retry on refusal; `app.py`
bridges GOOGLE_SEARCH_API_KEY/CX from Secrets. Google is fetched
through Google's APIs only — google.com scraping is blocked and
against Google's terms, so it is deliberately not done.

**New test T46** (`tests/test_pro16.py`), PASS: knowledge covers
exactly the analyser's 63 parameters; app question and range
question (with user value) answered from knowledge; alias sgpt
resolved; non-question demand ("tell me about dengue") fetches and
reads the top page; Google Custom Search fetch tried first when
configured and returns Source: Google; unconfigured Google fetch
is None; Gemini payload carries the google_search tool, reply cites
Sources (Google), system prompt contains the app knowledge;
emergency stays a rule reply, never fetched.

**Existing suites re-run:** test_agent.py (7), test_agent2.py (5),
test_agent3.py (7), test_pro5.py (16), test_pro6.py (7),
test_pro12.py (3), test_pro13.py (1), test_pro14.py (1),
test_pro15.py (1), test_pro16.py (1) — 49 checks, all exit 0,
including legacy T24/T25/T30 web/LLM routing. run_checks.py /
test_app.py still need Tesseract, absent in this VM (pre-existing).
Honest limits: no live Google/Gemini call was made here (Yuvaraj's
key is never used in this VM, and its Google Cloud restrictions
fix is still pending); grounding and Custom Search are verified
against mocked Google-shaped payloads.

---

# MediScan AI — Aurora Pro 15 — Tests run (13 Dec 2026, Python 3.12, Linux)

## What was tested and the results (Pro 15)

Pro 15 is a visual redesign only (professional glass UI, see
README). No logic, data or feature code changed.

**Visual verification** (headless Chromium screenshots against the
running app, streamlit 1.68.0): login gate (glass hero, centred
account card, primary button, glass inputs), overview after
registering a throwaway user through the real UI (menu navigation
with active pill and no radio dots, glass metric cards, quick
actions, account alert), reminders page (glass form panel, selects
and inputs). Two CSS selector bugs were caught by the screenshots
and fixed: the React Aria radio circle is
`label > div > div:first-child` (hiding the first div of the label
hid the whole menu text), and the active state is
`data-selected="true"`. Screenshots saved as
`mediscan-pro15-login.png` / `mediscan-pro15-overview.png`.

**New test T45** (`tests/test_pro15.py`), PASS: Inter, frosted
surfaces, hairline borders, menu navigation, primary-button split,
focus rings and centred auth card present; shimmer/orb/Space
Grotesk/neon glow absent; theme base aligned; login gate still
stops before any data load.

**Existing suites re-run:** test_agent.py, test_agent2.py,
test_agent3.py, test_pro5.py, test_pro6.py, test_pro12.py,
test_pro13.py, test_pro14.py, test_pro15.py — all exit 0.
run_checks.py / test_app.py still need Tesseract, absent in this
VM (pre-existing). Google Fonts is loaded from CDN; offline, the
UI falls back to system sans-serif with the same glass styling.

---

# MediScan AI — Aurora Pro 14 — Tests run (13 Dec 2026, Python 3.12, Linux)

## What was tested and the results (Pro 14)

Pro 14 fixes Yuvaraj's 13 Dec 2026 photo: "set reminder for
medicine sugar medicine at 5:00 p.m." created tomorrow 5:00 AM.
Reproduced first with his exact phrase at 12:47 — title "Medicine
sugar medicine p.m", 05:00 tomorrow. Two stacked causes in
`modules/agent.py`: `_TIME_12H` matched only bare "pm" (voice
transcription writes "p.m."), and `_extract_time_ml` claimed any
bare "H:MM" before the English AM/PM parser ran, so even
"5:00 pm" became 05:00. Fixes: dotted meridiem/minutes and
"o'clock" accepted; the multilingual reader only claims H:MM
with an o'clock or period word present.

**New test T44** (`tests/test_pro14.py`), PASS: his exact phrase
(today 17:00, clean title), "5 p.m", "5:00 pm", "9.00 p.m.",
"8 pm", "8:30 a.m.", "12:30 p.m.", "12:30 a.m.", 24-hour 17:30,
daily 7:30 am, Tamil மாலை 7:30 (19:30) and காலை 8 (08:00),
no-time clarification unchanged.

**Existing suites re-run:** test_agent.py, test_agent2.py,
test_agent3.py, test_pro5.py, test_pro6.py, test_pro12.py,
test_pro13.py, test_pro14.py — all exit 0. run_checks.py /
test_app.py still need Tesseract, absent in this VM (pre-existing).

---

# MediScan AI — Aurora Pro 13 — Tests run (13 Dec 2026, Python 3.12, Linux)

## What was tested and the results (Pro 13)

Pro 13 implements Yuvaraj's 13 Dec 2026 request: "Action should
only be taken place after the registration and user login and
remove the settings tab for mediX api key." Changes: `app.py`
(login gate before sidebar/data/pages — logged-out visitors get
only the language picker, hero and register/login tabs, then
`st.stop()`; Settings page and nav entry removed; Demo-mode
wording gone; About updated), `modules/i18n.py`
(`login_required_note` in en/ta/hi/te), `modules/agent.py`
(model-not-found message no longer points at Settings, all four
languages). The MediX key is owner-set only now (Streamlit Secrets
`MEDIX_API_KEY`, or `.medix_key` file); backend key functions are
unchanged. Same pins as Pro 10–12.

**New test T43** (`tests/test_pro13.py`), PASS: PAGES has no
"settings", no settings page branch, no key-input field, no Demo
mode note in app.py; the gate (note + `st.stop()`) sits before the
first `get_history` data load; gate note exists in all four
languages; MediX messages don't mention Settings; registration +
login round-trip on a throwaway DB and wrong password refused.

**AppTest verification** (streamlit 1.68.0): logged out — no
exceptions, 0 nav radios, 0 chat inputs, only `login_btn` /
`register_btn` buttons. Logged in (session preset) — no
exceptions, nav = 11 pages with no Settings, MediX chat present.

**Existing suites re-run:** test_agent.py (7 PASS),
test_agent2.py (5 PASS), test_agent3.py (7 PASS — T38 updated to
preset a logged-in user, since quick actions are now behind the
gate), test_pro5.py (16 PASS), test_pro6.py (7 PASS),
test_pro12.py (3 PASS), test_pro13.py (1 PASS) — all exit 0.

**Not run / pre-existing failures (honest limits):**
- `tests/run_checks.py` and `tests/test_app.py` need Tesseract OCR,
  which is not installed in this VM (apt unavailable). test_app.py
  was updated to preset a logged-in user for the gate; its OCR
  assertions still cannot run here. Both failures pre-date Pro 13.
- No live Gemini/OpenAI call was made (Yuvaraj's key is never used
  here).

---

# MediScan AI — Aurora Pro 12 — Tests run (12 Dec 2026, Python 3.12, Linux)

## What was tested and the results (Pro 12)

Pro 12 fixes two reports from Yuvaraj's deployed Streamlit Cloud app
(12 Dec 2026): the Health Summary page crash
(`ValueError: too many values to unpack (expected 4)` in
`create_health_summary_pdf`) and "Gemini / OpenAI API key settings
not working" (the saved key vanishing on Cloud restarts). Changes:
`modules/pdf_report.py` (unpack `latest[:4]`, "normally Absent" in
the Unit column, Present = red), `modules/agent.py`
(`MEDIX_API_KEY` environment key wins over `.medix_key`,
`medix_key_source()`, bad-request message names the Google Cloud
Console API-restrictions fix in en/ta/hi/te), `app.py`
(`st.secrets` → environment bridge, source-aware Settings banners,
About "New in Pro 12"). Same pins as Pro 10/11.

**Crash reproduced before the fix** with the exact values from
Yuvaraj's photo (Fasting Blood Glucose 108 Slightly High, LDL 121
High, Postprandial 198 High, Urine Glucose +1 Present):
`ValueError: too many values to unpack (expected 4)`. After the fix
the same data builds a valid PDF (3,032 bytes, `%PDF` header).

**New tests T40–T42** (`tests/test_pro12.py`), all PASS:
- T40 health-summary PDF with qualitative findings (mixed,
  qualitative-only, and empty histories; PDF text checked via
  PyMuPDF for "Urine Glucose", "+1", "normally Absent", "Present";
  Present status colour #DC2626).
- T41 key precedence: environment (Secrets) key wins over the file
  and is cleaned (quotes/whitespace), blank environment falls back
  to the file, `medix_key_source()` reports secrets/file/"".
- T42 bad-request message mentions "Gemini API" and
  "API restrictions" in all four languages.

**Existing suites re-run:** test_agent.py (7 PASS), test_agent2.py
(5 PASS), test_agent3.py (7 PASS, incl. T39 header-only transport),
test_pro5.py (16 PASS), test_pro6.py (7 PASS) — all exit 0.
The app was also booted headless (streamlit 1.68.0) and served
HTTP 200 with no startup exceptions.

**Not run / pre-existing failures (honest limits):**
- `tests/run_checks.py` (OCR/parser regression) could not run:
  Tesseract is not installed in this VM and apt was unavailable.
  Pro 12 does not touch OCR or parser code.
- `tests/test_app.py` fails with
  `KeyError: 'st.session_state has no key "latest_results"'` —
  verified identical on the unmodified Pro 11 tree, so it is a
  pre-existing environment/AppTest issue, not a Pro 12 regression.
- No live Gemini/OpenAI call was made (Yuvaraj's key is never used
  here); the live check is his Test key button after redeploying
  with `MEDIX_API_KEY` in Streamlit Secrets.

---

# MediScan AI — Aurora Pro 11 — Tests run (10 Dec 2026, Python 3.12, Linux)

## What was tested and the results (Pro 11)

Pro 11 is a key-transport fix only: same app code and same pins as
Pro 10 except the Gemini key is now sent in the `x-goog-api-key`
request header instead of as a `?key=` URL parameter
(`modules/agent.py`, three call sites), the Settings/About wording
about key formats, and the "bad-request" message (all four
languages). New test T39 proves the transport.

**Why the change.** On 10 Dec 2026 the MediX Test key failed on
Yuvaraj's deployed Streamlit Cloud app with Google HTTP 400, and
the key in the field started with "AQ.". That key is a real, valid
Gemini API key — Google AI Studio now issues keys in the new "AQ."
format as well as the older "AIza" format. The failure was the
transport: the app sent the key as `params={"key": key}`. Google's
current documented method is the `x-goog-api-key` header only, so
all three Gemini call sites now send the key only in that header
and `params={"key": key}` is gone entirely (the key never appears
in a URL, which can be logged). The key is NOT sent as
`Authorization: Bearer` — Google returns 401
API_KEY_SERVICE_BLOCKED for AQ. keys sent that way. The OpenAI
path is unchanged (Bearer header for keys starting "sk-").

**New test T39** (`tests/test_agent3.py`): with injected
`http_get`/`http_post` mocks capturing every call, `test_medix_key`
and `llm_answer` together make 4 Gemini calls (models-list GET +
generateContent POST each). Every captured call carries the key in
the `x-goog-api-key` header, sends no `key` query parameter, and
the key never appears in the URL. The OpenAI path is checked too:
exactly 1 call, Bearer header, no `x-goog-api-key`, no `?key=`.

**Results (fresh venv, Python 3.12.3, Pro 10 pins installed from
PyPI; Tesseract 5.3.4 present):**
- `tests/test_agent3.py`: ALL PASS — T33, T34, T35, T36, T37,
  **T39 (new, header-only transport + OpenAI Bearer unchanged)**,
  T38.
- `tests/test_agent.py`: ALL PASS (T23–T27).
- `tests/test_agent2.py`: ALL PASS (T28–T32).
- `tests/test_pro5.py`: ALL PASS (P1–P15; gauges 38/38).
- `tests/test_pro6.py`: ALL PASS (T16–T20).
- `tests/run_checks.py`: ALL PASS (T1–T13, T8, T9, T10a–e;
  T10f skipped as before — gTTS rate-limited from this VM;
  RANGES 57 + DUAL_RANGES 6 = 63).
- `tests/test_app.py`: APPTTEST ALL PASS (clean lab 10 parameters
  with the same statuses as Pro 9/10; multi-panel 38 numeric + 8
  qualitative; PPBS 198.0 High + urine glucose +1 Present).
- Live server smoke run: `streamlit run app.py` serves **HTTP
  200**, no tracebacks in the log.

**Honest limits.**
1. **No live key test was possible here.** The user's key is never
   used in this VM, and there is no working Gemini key here at
   all — the success path against the real Google API is covered
   by the mocked T39 test plus Yuvaraj's own Test key button after
   redeploying. The 400-from-Google behaviour itself is unchanged
   from Pro 9's live check (a fake key returns Google's real 400
   "API key not valid").
2. **His deployed Streamlit Cloud app needs a redeploy from the
   Pro 11 zip for the fix to take effect** — the running Cloud app
   is still Pro 10 code. The saved key itself does not need to
   change: an AQ. key that failed before works once the app sends
   it in the header.
3. The `.bat` was not run on Windows (same limit as every previous
   version). No Python 3.15 exists in this VM; the Pro 10 pins are
   unchanged, so the Pro 10 cp315 wheel evidence still stands.
4. Streamlit 1.68 still prints the `st.components.v1.html`
   deprecation warning at startup ("will be removed after
   2026-06-01"); it still works.
5. The medical disclaimer is untouched. No API key is reproduced
   anywhere in the code, tests, docs or this file — T39 uses only
   the fake string "AIzaSyTestGeminiKey" and "sk-test-openai-key".

## What was tested and the results (Pro 10)

Pro 10 is a Python-compatibility update only: same app code as Pro 9
except `datetime.utcnow()` → `datetime.now(timezone.utc)` in
`modules/database.py` (reminder .ics export), plus new pins in
`requirements.txt` and a launcher that accepts Python 3.12–3.15.

**Why the re-pin.** On 8 Dec 2026 the Pro 9 install on Yuvaraj's Acer
laptop (Python 3.15.1) failed: pip tried to build pandas 2.2.3 from
source (no cp315 wheel) and Meson could not find Visual Studio
`vswhere.exe`. Every new pin was checked against the PyPI JSON API for
a cp315 wheel (or a universal/abi3 wheel) and `requires_python`
allowing 3.15, then the whole set was resolved with
`pip install --dry-run --only-binary=:all: --python-version 3.15
--platform win_amd64 -r requirements.txt` — it resolves cleanly, 41
packages, nothing needs compiling. Resolved versions include
pyarrow 26.0.1 and watchdog 7.1.1 (cp315 wheels) and protobuf 7.36.2 /
tornado 6.6.2 (abi3 wheels). New pins: streamlit 1.68.0, pandas 3.1.2,
numpy 2.5.5, plotly 7.2.0, PyMuPDF 1.26.7, Pillow 13.0.0,
pytesseract 0.3.13, reportlab 5.1.3, gTTS 2.5.4,
SpeechRecognition 3.18.0, requests 2.34.2.

**Deliberate hold-back: PyMuPDF 1.26.7, not 2.2.** PyMuPDF 2.2 depends
on `onnxruntime`, and the newest onnxruntime (1.32.0) ships no cp315
wheel (wheels stop at cp314) — a dry-run with PyMuPDF 2.2 failed on
exactly that (`No matching distribution found for onnxruntime`).
1.26.7 ships a `cp310-abi3` wheel that works on 3.15, and the app uses
only `fitz.open`, `page.get_text` and `page.get_pixmap`, unchanged
since 1.24.14.

**Removed-API audit (grep over app.py + modules/ + tests/).** No use of
`cgi`, `imp`, `inspect.getargspec`, `asyncio.coroutine`,
`locale.format`, `collections` ABCs, `distutils`, deprecated `typing`
aliases, numpy 2.0 removals (`np.NaN`, `np.float_`, `np.trapz`, …),
pandas removed APIs (`inplace=True`, `DataFrame.append`,
`fillna(method=…)`, `iteritems`, `Int64Index`, …) or Streamlit
`experimental_*` / `st.cache`. The only hit was `datetime.utcnow()`
in `modules/database.py:399` — fixed as above (deprecated in 3.12,
still present in 3.15, fixed anyway).

**Test run (this VM, Python 3.12.3, fresh venv, new pins installed
from PyPI): ALL PASS.** `tests/test_agent3.py` 6/6 (T33–T38, incl.
Tamil/Hindi/Telugu reminders, model-from-list, real-call Test key,
nav quick actions). `tests/test_agent.py` 5/5 (T23–T27).
`tests/test_agent2.py` 5/5 (T28–T32). `tests/test_pro5.py` ALL PASS
(P1–P15; gauges 38/38). `tests/test_pro6.py` ALL PASS (T14–T20;
platelet position-in-range, severity colours, cholesterol alias
guard). `tests/run_checks.py` ALL PASS (T1–T13, T8, T9, T10a–e;
T10f skipped as before — gTTS rate-limited from this VM; RANGES 57 +
DUAL_RANGES 6 = 63 numeric tests). `tests/test_app.py` APPTTEST ALL
PASS (clean lab 10 parameters with the same statuses as Pro 9;
multi-panel 38 numeric + 8 qualitative; PPBS 198.0 High + urine
glucose +1 Present). Live server smoke run: `streamlit run app.py`
serves HTTP 200 on localhost.

**Honest limits (Pro 10).** There is no Python 3.15 in this VM, so
the 3.15 install itself was NOT run here. What was verified: (a)
every pin — direct and transitive — resolves to a prebuilt wheel for
cp315 / win_amd64 (`pip --dry-run` above), and (b) the full test
suites pass on Python 3.12 with the new pins. The first real Python
3.15 run is Yuvaraj's laptop. The pandas jump 2.2.3 → 3.1.2 is a
major version: the suites pass, but pandas 3 changes string-dtype
defaults and copy-on-write behaviour, so real lab reports should
still be spot-checked on first use. `st.components.v1.html` prints a
Streamlit 1.68 deprecation warning ("will be removed after
2026-06-01") at startup — it still works, but a future Streamlit
will need `st.iframe` instead; flagged, not changed. Python 3.11 is
no longer supported (numpy 2.5.5 needs >= 3.12). The .bat was not
run on real Windows (same limit as before). The medical disclaimer
is untouched.

# MediScan AI — Aurora Pro 9 — Tests run (6 Dec 2026, Python 3.12, Linux)

## What was tested and the results (Pro 9)

Run: `python tests/test_agent3.py` (new) plus the full regression
`python tests/run_checks.py`, `python tests/test_app.py`,
`python tests/test_pro5.py`, `python tests/test_pro6.py`,
`python tests/test_agent.py` and `python tests/test_agent2.py` in the
project folder (all seven also re-run on a clean unzip of the final
zip — same results), plus a live server + Playwright screenshot run.

**Full regression: ALL PASS.** `run_checks.py` passes every check
(T1–T13, T8, T9, T10a–e; T10f skipped as before — gTTS rate-limited
from this VM). `test_app.py` passes (AppTest all pages, no exceptions).
`test_pro5.py` passes 16/16 (P1–P15). `test_pro6.py` passes 7/7
(T14–T20). `test_agent.py` passes 7/7 (T21–T27). `test_agent2.py`
passes 5/5 (T28–T32) — T28/T30/T31 were updated for the new live-model
contract (the models-list GET is mocked alongside the POST; T31 now
checks a real generateContent call instead of the list only).

**New Pro 9 checks (`tests/test_agent3.py`): 6/6 PASS.**
- **T33 detect_language.** Tamil, Hindi (Devanagari), Telugu, English, a mixed Tamil/English line and an empty message all detect correctly.
- **T34 single-language replies.** A Tamil reminder command gets a Tamil-only confirmation (no Latin letter anywhere in it) and a Tamil-only "what time?" question when the time is missing; Hindi and Telugu confirmations carry only their own script; an English confirmation carries no Indic script. The Tamil explain-my-report has Tamil headings, plain sentences and disclaimer (lab names and units stay English, by design) with no English heading leaking in. A Tamil LLM-failure note shows the Tamil note and Tamil reason, and the English sentence "The AI key didn't work" does not appear.
- **T35 Tamil/Hindi/Telugu reminder parsing.** 13 cases: Tamil morning/evening/night, every day, tomorrow, Tamil numerals (௮ = 8), a weekday (Tuesday -> weekly, next Tuesday); Hindi morning/every day/tomorrow; Telugu morning/every day/tomorrow — each with the right time, repeat, title, date and kind. A Tamil 8 am command at 10:00 moves to tomorrow; a Tamil command with no time asks for the time and creates nothing. End-to-end: a Tamil command through `agent_reply` creates a real reminder row in the database (Demo mode, no login) — title "மாத்திரை", 08:00, once, Medicine.
- **T36 model-from-list selection.** Mocked live lists: both flash models live -> 2.0-flash is called first; only 1.5-flash live -> it is called; neither preferred model live -> the first live generateContent model is called; an embedding-only model is excluded from the list; an empty live list returns (None, "model-not-found") without calling generateContent; a 401 on the list itself returns (None, "unauthorized") without calling generateContent.
- **T37 Test-key-does-a-real-call.** Mocked models list 200 + generateContent 200 -> "Key works"; list 200 + generateContent 404 on both models -> model-not-available, NOT "works" (the Pro 8 paradox case).
- **T38 nav quick actions (AppTest).** Clicking "Analyze Lab Report", "Patient Dashboard" and "Reminders" on the Overview page each switches the page with no StreamlitAPIException — the crash from Pro 8 is gone.

**Live check (not mocked):** this VM's `requests` reaches Google through the egress proxy, so the real models-list and generateContent calls were run against the real Google API with a fake key: both return Google's real 400 "API key not valid", classified as "bad-request" with the plain message. A real working key was not available here, so the success path (a key that actually answers) is covered by the mocked tests T36/T37 only — if your key still says it does not work in the app, press "Test key" and read the exact reason it gives.

**Live server + Playwright screenshots** (`~/workspace/mediscan/screenshot_pro9.py`, fresh copy in /tmp so the real database and any saved key are untouched; the fake key exists only in the /tmp copy):
- `MediScan_Pro9_Tamil_Reminder.png` — a Tamil reminder command in the MediX chat with the Tamil-only confirmation, and the reminder visible in the Reminders list. Read back, no layout problems.
- `MediScan_Pro9_Nav_Analyze.png` — the Overview page after clicking "Analyze Lab Report": the Analyze page is open, no error. Read back.
- `MediScan_Pro9_Test_Key.png` — the Settings page after pressing "Test key" with the fake key: the classified result (the real Google error, in plain words). Read back.

## What was tested and the results (Pro 8)

Run: `python tests/test_agent2.py` (new) plus the full regression
`python tests/run_checks.py`, `python tests/test_app.py`,
`python tests/test_pro5.py`, `python tests/test_pro6.py` and
`python tests/test_agent.py` in the project folder (all six also
re-run on a clean unzip of the final zip — same results), plus a live
server + Playwright screenshot run.

**Full regression: ALL PASS.** `run_checks.py` passes every check
(T1–T13, T8, T9, T10a–e; T10f skipped as before — gTTS rate-limited
from this VM). `test_app.py` passes (AppTest all pages, no exceptions).
`test_pro5.py` passes 16/16 (P1–P15). `test_pro6.py` passes 7/7
(T14–T20). `test_agent.py` passes 7/7 (T21–T27).

**New Pro 8 checks (`tests/test_agent2.py`): 5/5 PASS.**
- **T28 LLM error classifier.** Mocked 401, 403, 400, 429, 500, a 200 with no candidates, a `Timeout` and a `ConnectionError` each map to the right error code (unauthorized / bad-request / quota / request-failed / no-answer / timeout / offline) with the plain message (the 401 message mentions API restrictions); no message ever contains the key, and no raw exception text leaks into a message. The classified reason also reaches the chat reply ("The AI key didn't work — Google rejected this key...") instead of "(request-failed)".
- **T29 key hygiene.** A key saved as `"  AIzaSyTestKey123 \n"`, `'"AIzaSyTestKey123"'`, `"'sk-testkey123'"` or with a trailing newline all load back clean.
- **T30 Gemini model fallback.** Mocked 404 on gemini-2.0-flash retries gemini-1.5-flash and returns its answer; 404 on both returns (None, "model-not-found"); the fallback also works through `agent_reply` (web lookup finds nothing first, then the LLM fallback answers).
- **T31 "Test key".** No key → plain "No key is saved yet"; mocked models-list 200 → "Key works — MediX can use Gemini." with the 10s timeout on the call; mocked 401 → the API-restrictions message with no key in it; mocked `ConnectionError` → the offline message; an sk- key is tested against the OpenAI models endpoint.
- **T32 clear chat.** A state with 2 messages + pending reminder + last answer + just_replied is emptied to the greeting only; the pending reminder and last answer are cleared and Dr. MediX goes back to idle.

**Live check (not mocked):** this VM's `requests` reaches Google through the egress proxy, so `test_medix_key` and `llm_answer` were run against the real Google API with a fake key (temp `.medix_key`, cleared afterwards): both return Google's real 400 "API key not valid", classified as "bad-request" with the plain message. A real working key was not available here, so the success path is covered by the mocked tests T30/T31 only.

**Live server + Playwright screenshots** (`~/workspace/mediscan/screenshot_pro8.py`, fresh copy in /tmp so the real database and any saved key are untouched; the fake key exists only in the /tmp copy):
- `MediScan_Pro8_Settings.png` — Settings page: Test key button next to Save/Clear, the "Get a free key at Google AI Studio…" help line, and the red classified message after pressing Test key with the fake key ("Google rejected the request — the key may have extra spaces or quotes…"). Read back, no layout problems.
- `MediScan_Pro8_Clear_Chat.png` — after tapping Clear chat: the sidebar shows only the greeting ("Hello! I'm MediX…") and the Clear chat button; the two earlier messages (hemoglobin answer, reminder confirmation) are gone. Read back. (`MediScan_Pro8_Clear_Chat_Before.png` shows the same sidebar before clearing.)

**Honest limits (Pro 8):** the success path (a real working key → a real Gemini answer) was not verified live — no working key was available on this VM; it is covered by mocked tests only. The Tamil/Hindi voice round-trip is still unverified live (gTTS rate-limited from this VM, same as before). The .bat was not run on real Windows (same limit as before); the key file `.medix_key` is excluded from the zip and from the test run's temp copy.

## What was tested and the results (Pro 7)

Run: `python tests/run_checks.py`, `python tests/test_app.py`,
`python tests/test_pro5.py`, `python tests/test_pro6.py` and the new
`python tests/test_agent.py` in the project folder (all five also
re-run on a clean unzip of the final zip — same results), plus a live
server + Playwright screenshot run with the Pro 6 synthetic report.

**Full regression: ALL PASS.** `run_checks.py` passes every check
(T1–T13, T8, T9, T10a–e; T10f skipped as before — gTTS rate-limited
from this VM). `test_app.py` passes (AppTest all pages, no exceptions).
`test_pro5.py` passes 16/16 (P1–P15). `test_pro6.py` passes 7/7
(T14–T20). RANGES count unchanged: 57 single-form + 6 dual-form = 63
numeric tests.

**New Pro 7 checks (`tests/test_agent.py`): 7/7 PASS.**
- **T21 reminder parsing (6 cases + past-time + no-time).** "remind me to take my tablet at 8 pm" → Once, 20:00, title "Take my tablet", today; "every day at 7:30 am" → Daily 07:30; "tomorrow 9 am" → tomorrow 09:00; "remind me at 14:30" → 14:30; "on Monday at 9 am" → Weekly, next Monday 09:00; a time already past today (8 pm asked at 21:00) moves to tomorrow with `moved_to_tomorrow`; "remind me to take medicine" with no time → `needs_time`, creates nothing.
- **T22 agent reminder flow (callback + real DB + .ics + pending follow-up).** `agent_reply` creates via the callback and the confirmation shows "Created reminder: Take my tablet — today at 8:00 PM"; the no-time case asks "What time should I remind you?" and creates nothing; a bare "8 pm" follow-up completes the pending reminder (20:00). Against the real `add_reminder` on a temp DB the row is "Take my medicine", 07:30, Daily, and its .ics carries `RRULE:FREQ=DAILY`.
- **T23 explain-my-report.** Every flagged value (FBG, LDL, Total Cholesterol, Vitamin D) appears with value + range + status + a plain sentence; the normal value (Hemoglobin 14) is in the one-line summary; urine findings are listed with their reference ("normally Absent"); the disclaimer ("does not diagnose") is present; no report → the plain "don't have an analyzed report" message.
- **T24 web lookup with MOCKED HTTP (no live network).** DuckDuckGo hit returns the abstract + source + link and the call carries the 8s timeout; an empty DuckDuckGo answer falls back to the Wikipedia summary; both empty → `not_found`; a `ConnectionError` → `offline` with no crash, and `agent_reply` says "I can't reach the internet right now"; a web hit renders in the chat reply with "Source: Wikipedia" + the link + the disclaimer.
- **T25 LLM key handling.** No key → `llm_answer` returns `(None, "no-key")` and `requests.post` is never called; `agent_reply` with no key answers from web/rules. A bad key (mocked 401) → `(None, "unauthorized")` and the chat reply says the key didn't work and falls back gracefully. A Gemini-shaped key with a mocked 200 reply is used (gemini-2.0-flash URL, 15s timeout).
- **T26 Dr. MediX.** All three states render with their state class and default bubble; the fragment contains no `http://`, `https://` or `url(` (no external URLs); the speaking bubble shows the passed reply truncated to ~200 characters; bubble text is HTML-escaped; the compact version carries its class.
- **T27 key storage.** Save/load/clear round-trips through `.medix_key`; the key string appears in neither a generated PDF nor a CSV export.

**Live server + Playwright screenshots** (`~/workspace/mediscan/screenshot_pro7.py`, fresh copy in /tmp so the real database and any saved key are untouched):
- `MediScan_Pro7_Home_Doctor.png` — homepage hero with the small Dr. MediX (bubble "Ask me about your report!"), read back: renders correctly.
- `MediScan_Pro7_Reminder.png` — after "remind me to take my tablet at 8 pm": the sidebar shows the speaking doctor whose bubble is the confirmation ("✅ Created reminder: Take my tablet — today at 8:00 PM…"), and the Reminders page "Upcoming reminders" list shows "Take my tablet · Medicine · 2026-12-06 · 8:00 PM · Set by MediX" with Done / .ics / delete. Read back, no layout problems. Note: the VM clock is UTC (16:51 UTC = 22:21 IST at run time), so 8:00 PM had not passed in VM time and the reminder was set for today; the past-time → tomorrow path is covered by the T21 unit test instead.
- `MediScan_Pro7_Explain_Report.png` — "explain my report" answer in the chat, flagged values first with value, range, status and a plain sentence. Read back.
- `MediScan_Pro7_Web_Lookup.png` — "what is creatinine" answered with the source shown ("Source: DuckDuckGo — https://duckduckgo.com/?q=what+is+creatinine") plus the disclaimer. Read back. **This shot used the canned demo transport** (`MEDISCAN_DEMO_WEB` env var pointing at a JSON file), because this VM's browser has no internet and the live DuckDuckGo/Wikipedia lookup cannot run here; the same fetch → render → source-link path is covered by the mocked test T24. The demo file is never shipped in the zip.

**Honest limits (Pro 7):**
- The live web lookup and the LLM calls were NOT verified against the real internet from this VM (no internet here): the transport is covered by mocked tests (T24/T25) and the UI render by the canned-demo screenshot. On a machine with internet, the DuckDuckGo/Wikipedia lookup should work as written; if it does not, MediX says so plainly and falls back.
- The "working" doctor state is the Streamlit spinner while a reply is produced — the doctor component itself cannot receive live state mid-run, so a screenshot of the fast-typing state was not captured; the state is covered by the T26 render test.
- The Tamil/Hindi voice round-trip is still unverified live (gTTS rate-limited from this VM, same as before); the reminder parsing itself is language-independent for the tested English commands.
- The .bat was not run on real Windows (same limit as before); the key file `.medix_key` is excluded from the zip and from the test run's temp copy.
- The doctor speaks the latest reply until a new message is sent (he is idle only before the first reply in a session).

## What was tested and the results (Pro 6)

Run: `python tests/run_checks.py`, `python tests/test_app.py`,
`python tests/test_pro5.py` and the new `python tests/test_pro6.py` in
the project folder (all four also re-run on a clean unzip of the final
zip — same results), plus a live server + Playwright screenshot run
with a synthetic report built for the two bugs.

**Full regression: ALL PASS.** `run_checks.py` passes every check
(T1–T13, T8, T9, T10a–e; T10f skipped as before — gTTS rate-limited
from this VM). `test_app.py` passes: app loads with no exceptions;
clean lab 10/10; multi-panel PDF 38 numeric + 8 qualitative;
postprandial PDF PPBS 198 High + prediabetes note + both urine
findings; compare page renders. `test_pro5.py` passes 16/16 (P1–P15).
RANGES count unchanged: 57 single-form + 6 dual-form = 63 numeric tests.

**Updated expectations (Pro 6 severity, not regressions):** several
old assertions changed from "High"/"Low" to "Slightly High"/"Slightly
Low" because the values are within 20% of the range edge — clean-lab
FBG 105 (6% over) and Creatinine 1.4 (8% over) are now Slightly High;
multi-panel CRP 12 is exactly 20% over, so now Slightly High (ESR 35
and Ferritin 450 stay High); T4 Platelet 145 is 3% below 150, so now
Slightly Low; T11 Lymphocytes 0.8 is exactly 20% below, so now
Slightly Low, and Urine Specific Gravity 1.035 is 0.5% over, so now
Slightly High. P11's expected English summary lines changed only for
the urine finding, which now carries its reference.

**New Pro 6 checks (`tests/test_pro6.py`): 7/7 PASS.**
- **T14 raw-count conversion (13 rows + printed-range tiebreak).**
  "Platelet Count 2,45,000 /µL" → 245, unit 10^3/uL, Normal (with
  and without a printed range); "WBC Count 6,800 /µL" → 6.8 Normal;
  "RBC Count 49,20,000 /µL" → 4.92 Normal; "2.5 lakh/uL" → 250
  Normal; "7,200 cells/uL" → 7.2 Normal; "Platelet 380 10*3/uL"
  (Tesseract misread) → 380 Normal; "WBC 6.8 10^3/uL" → 6.8 Normal;
  "RBC 4.92 10^6/uL" → 4.92 Normal; "Platelet 380 /uL" stays 380
  Normal; "WBC 7200 /µL" → 7.2 Normal; tiebreak case "WBC Count
  800 /µL 4,000-11,000" → 0.8 Low, and the stored printed range is
  scaled to "150–450" for the platelet case.
- **T15 severity 20% rule (16 cases + low==0 guard + i18n).** FBG 104
  Slightly High, Total Cholesterol 212 Slightly High, HbA1c 5.8
  Slightly High, LDL 138 High, FBG 134 High, PPBS 198 High, Vitamin
  D 15 Low, Hemoglobin 11 Slightly Low; exactly 20% over (LDL 120,
  CRP 12) and exactly 20% below (Hemoglobin 9.6) are Slightly;
  low == 0 cannot divide by zero; "Slightly High"/"Slightly Low"
  translate in Tamil, Hindi and Telugu.
- **T16 position-in-range chart data.** Platelet 245 → 31.7% position
  (inside the 0–100 band); FBG 104 → 117.2%, LDL 138 → 138%,
  Total Cholesterol 212 → 106%, HbA1c 5.8 → 112.5%, Vitamin D 15 →
  −6.25%; every position is inside the [−50, 150] clamp; the raw
  245000 never appears in the analysed results or the plotted data; a
  parameter with no built-in range has no position.
- **T17 qualitative reference visible everywhere.** Summary lines read
  "Urine Glucose: +1 (Present; normally Absent)", "Urine Nitrites:
  Positive (Present; normally Negative)", "Urobilinogen: Normal
  (Normal; normally Normal)"; the flagged list carries the reference;
  compare qual rows carry it; the doctor-pack text reads "Urine
  Glucose: +1 | Present (normally Absent)"; the doctor-pack PDF and
  the main PDF both contain the finding and its reference (verified
  by extracting the PDF text); every parsed finding stores a
  reference; old saved rows without "reference" still show the real
  one via the QUALITATIVE table.
- **T18 compare trends with Slightly statuses.** Normal → Slightly
  High is "Worsened"; Slightly High → Normal is "Improved"; Slightly
  High 115 → 104 (closer to the range) is "Improved".
- **T19 gauge bar colours.** High/Low red (#ff4d6d), Slightly
  High/Low amber (#f59e0b), Normal green (#2ee6a6).
- **T20 cholesterol alias guard.** With LDL listed before Total
  Cholesterol, Total Cholesterol still reads 212 (not LDL's 138);
  LDL 138 and HDL 45 read correctly.

**Synthetic end-to-end report** (`~/workspace/mediscan/pro6_synthetic_report.pdf`,
built by `make_pro6_fixture.py`): Platelet Count 2,45,000 /µL,
FBG 104, LDL 138, HbA1c 5.8, Total Cholesterol 212, plus Hemoglobin
14.2, HDL 45, Creatinine 0.9, Vitamin D 32, WBC 7,200 cells/uL,
Urine Glucose +1, Urine Ketone Bodies Absent. Run through
`extract_document` → parser → analyser, the detections are:
Hemoglobin 14.2 Normal; FBG 104 Slightly High; Total Cholesterol 212
Slightly High; LDL 138 High; HDL 45 Normal; HbA1c 5.8 Slightly High;
Creatinine 0.9 Normal; Vitamin D 32 Normal; WBC 7.2 Normal;
Platelet 245 (10^3/uL) Normal; Urine Glucose +1 Present (ref Absent);
Urine Ketone Bodies Absent Normal (ref Absent).

**Live server + Playwright** (`~/workspace/mediscan/screenshot_pro6.py`):
uploaded the synthetic PDF in the running app; "Analysis complete —
10 parameter(s) + 2 other finding(s) detected." Screenshots read back
by the agent:
- `MediScan_Pro6_Results.png` — results table: Platelet Count 245,
  10^3/uL, 150–450, Normal (green); FBG 104 / Total Cholesterol 212 /
  HbA1c 5.8 Slightly High (amber); LDL 138 High (red).
- `MediScan_Pro6_Analytics.png` — donut Normal 60% / Slightly High
  30% / High 10%; position-in-range chart with the green 0–100 normal
  zone, green diamonds inside it (Platelet ≈ 32%), amber diamonds just
  past 100 (FBG, Total Cholesterol, HbA1c) and a red diamond at 138
  (LDL); no giant bar; the "relative to its own reference range" note
  is shown. The raw 245000 appears nowhere on either page.
- `MediScan_Pro6_Analytics_Cards.png` / `MediScan_Pro6_Analytics_Findings.png` —
  parameter cards show the converted values (Platelet 245, WBC 7.2,
  FBG 104 Slightly High amber, LDL 138 High red); the "Other
  findings" block lists Urine Glucose +1 / Reference Absent /
  Present (red) and Urine Ketone Bodies Absent / Absent / Normal
  (green), with the "cannot be plotted on a chart" note.

## Real bugs caught by testing Pro 6 (fixed before packaging)
1. **The bare "cholesterol" alias claimed LDL rows.** While building
   the synthetic report with LDL listed before Total Cholesterol,
   Total Cholesterol read 138 (LDL's value). Fixed by excluding
   "ldl"/"hdl"/"vldl" lines from Total Cholesterol's alias match
   (T20 proves it).
2. **The 20% boundary was float-fragile.** Hemoglobin 9.6 vs a low of
   12 is exactly 20% below, but binary floating-point made the ratio
   0.20000000000000004, so it read Low instead of Slightly Low.
   `severity_status` now allows a 1e-9 epsilon (T15 proves the
   boundary cases).
3. **Playwright `inner_text` misses canvas-rendered dataframe cells.**
   The analytics "Other findings" table is a Streamlit dataframe
   (canvas grid): its cell text is in `textContent`/HTML, not
   `innerText`. The screenshot script checks `textContent` for those
   rows. This is a test-script fix only, not an app bug.

## Honest limits (Pro 6)
- The .bat file and the app were NOT run on a real Windows machine
  (none here). The batch file was reviewed line by line, and the
  pinned packages were installed and run on Linux.
- Voice transcription and spoken answers need internet. Google's free
  TTS can rate-limit (429) — if it does, the written answer is still
  shown. The live Tamil/Hindi voice round-trip was NOT verified here
  (gTTS 429); the auto-detect selection logic was verified with canned
  transcripts.
- The downloadable summary PDF is in English only (the PDF font cannot
  render Tamil / Hindi / Telugu script); the summary shown in the app
  is in the chosen language. The doctor-sharing questions stay English.
- The real 3D view was NOT verified inside the app's own browser here
  — only the SVG fallback was (same limit as Pro 5: this VM's browser
  has no internet). Not part of this task; the 3D page was not changed
  in Pro 6 except for the severity colours in the organ panel.
- Tesseract is present on this VM (`/usr/bin/tesseract`, checked
  before the run — it was NOT wiped this time).

---

# MediScan AI — Aurora Pro 5 — Tests run (6 Dec 2026, Python 3.12, Linux)

## What was tested and the results (Pro 5)

Run: `python tests/run_checks.py`, `python tests/test_app.py` and the new
`python tests/test_pro5.py` in the project folder (all three also re-run
on a clean unzip of the final zip — same results), plus a live server +
Playwright screenshot run.

**Full regression: ALL PASS.** `run_checks.py` passes every Pro 4 check
(T1–T13, T8, T9, T10a–e; T10f skipped as before — gTTS rate-limited
from this VM, the live Tamil voice round-trip is still unverified and
the selection logic is covered by the canned tests). RANGES count
unchanged: 57 single-form + 6 dual-form = 63 numeric tests.
`test_app.py` passes: app loads with no exceptions; clean lab 10/10;
multi-panel PDF 38 numeric + 8 qualitative (CRP/ESR/Ferritin High,
decimal commas correct); postprandial PDF PPBS 198 High + prediabetes
note + both urine findings; compare page renders.

**New Pro 5 checks (`tests/test_pro5.py`): 16/16 PASS.**
- **P1 register → login OK.** **P2** wrong password / unknown email
  rejected (returns None, never a crash). **P3** duplicate email
  rejected ("An account with that email already exists. Log in
  instead."). **P4** short password rejected ("Password must be at
  least 6 characters."). **P5** bad email rejected. **P6** mismatched
  confirmation rejected.
- **P7 salted hashes.** Two accounts with the same password
  ("secret123") get different hashes and different salts; the password
  appears nowhere in plain text in the database; hashes are 64-hex-char
  SHA-256 digests (PBKDF2-HMAC-SHA256, 100,000 iterations).
- **P8 per-user isolation.** User A's report ("Alice CBC") and reminder
  ("Alice med") are invisible to user B (who sees only "Bob CBC"), and
  both are visible in Demo mode (user_id=None); A's profile is "Alice",
  B's is empty.
- **P9 migration from a Pro 4 database.** An old database built with
  the exact Pro 4 schema (no `users` table, no `user_id` columns,
  profile `id CHECK (id = 1)`) migrates cleanly: the old report, the
  old profile (Old Name, age 51) and the old reminder are all kept, and
  the `users` table plus `user_id` columns appear. **P9b** the same
  without an `updated_at` column in the old profile table also migrates
  (the copied row is stamped with the current time).
- **P10 summary in 4 languages.** From the same two-report fixture the
  summary has 6 lines, 3 parameters and 2 flagged values in English,
  Tamil, Hindi and Telugu; each translation contains its own script
  (Tamil / Devanagari / Telugu); parameter names stay English and
  numbers stay as they are.
- **P11 English summary byte-identical to Pro 4.** All 6 lines match
  the Pro 4 wording exactly, including "Fasting Blood Glucose rose
  from 110 mg/dL (2026-12-01) to 134 mg/dL (2026-12-05), currently
  High." and "Urine Protein: latest +1 (2026-12-05), Present."
- **P12 gauges: 38/38 figures** for the multi-panel fixture; an empty
  latest report produces no figures and no crash.
- **P13 organ mapping: only real links.** A synthetic results list
  covering every organ maps Heart → cholesterol/Troponin I/CK-MB/BNP/
  CRP, Kidney → Creatinine/Urea/Uric Acid/BUN, Liver → ALT/AST/
  Bilirubin/Albumin/ALP/GGT/LDH, Pancreas → glucose/HbA1c, Blood →
  Hemoglobin/WBC/RBC/Platelets, Thyroid → T3/TSH, Bones → Calcium/
  Vitamin D; Lungs, Brain and Stomach map to nothing. The fixture
  mapping agrees (Troponin I, CK-MB, BNP, CRP, hs-CRP for the heart).
- **P14 anatomy HTML.** `assets/anatomy.html` contains the organ data,
  the `showFallback` code, the Three.js CDN script tag and the
  `__PARAMS_JSON__` / `__HAS_REPORT__` placeholders; the app's JSON
  injection parses back to the same 10-organ mapping.
- **P15 doctor questions stay English.** `consultation_prep` returns 6
  questions with no Tamil / Hindi / Telugu script in them.

**AppTest for the new pages: PASS** — the app starts with no
exceptions; the "3D Body" page renders (the component loads without
error); the Health Summary page renders in Tamil when the summary
language selector is switched (Tamil script present in the summary
lines); the homepage renders.

**Live server + screenshots: PASS** — `streamlit run app.py` serves
HTTP 200. Screenshots (read back and layout-checked):
`MediScan_Pro5_Home.png` (hero, live stats 13 reports / 55 parameters
/ 46 flagged on the seeded dev database, quick actions, Account
section with the Demo-mode note and Log in / Register tabs),
`MediScan_Pro5_Auth.png` (the Register form: Your name, Email,
Password, Confirm password, Register button, plus the feature cards),
`MediScan_Pro5_3DBody.png` (3D Body page: the SVG fallback diagram
with its honest note, the Heart panel with CRP 12 mg/L High in red,
and the first row of gauges), `MediScan_Pro5_3DBody_Gauges.png`
(nine gauges: Neutrophils 55 %, Lymphocytes 30 %, Monocytes 6 %,
Eosinophils 2 %, Basophils 1 %, MCV 88 fL, MCH 30 pg, MCHC 34 g/dL,
RDW 13.2 %), and `MediScan_Pro5_3DBody_3D.png` (the real 3D view —
see the honest limits below for how it was verified).

## Real bugs caught by testing Pro 5 (fixed before packaging)
1. **The register handler in app.py used the wrong return shape.**
   `register_user` returns `(True, user)` on success and `(False,
   error)` on failure, but the first version of the homepage treated
   the return value as "an error string, or None on success" — so a
   successful registration would have shown an error. Fixed to unpack
   the tuple; the Pro 5 test (P1) proves register → logged in.
2. **The profile migration crashed on a profile table without
   `updated_at`.** `_migrate_profile_table` copied `updated_at` from
   the old table unconditionally, so a very old database (Pro 4 does
   have `updated_at`, but an older one might not) would have crashed
   `init_db()` on startup. The migration now checks whether the column
   exists and stamps the copied row with the current time if it does
   not (P9b proves it).

## Honest limits (Pro 5)
- **The real 3D view was NOT verified inside the app's own browser
  here — only the SVG fallback was.** This VM's browser cannot reach
  the internet at all (Chromium gets `ERR_TUNNEL_CONNECTION_FAILED`
  for cdnjs, Google Fonts and Streamlit's own metrics endpoint; the
  egress proxy that `curl` uses refuses Chromium's tunnel), so inside
  the running app the viewer always shows the SVG fallback — which is
  the designed behaviour, and the fallback itself is verified working
  (clickable organs, Heart panel with real values, honest note). The
  real Three.js view WAS verified separately: the exact same
  `assets/anatomy.html` with the CDN script pointed at a local copy
  of three.min.js r158 (downloaded with curl, which does reach the
  CDN — 200) renders a canvas with the glass body and all organs, no
  page errors, and the organ buttons work (Liver → Direct Bilirubin /
  GGT / LDH; Lungs → "No lab test in this app measures this
  directly."). On a computer with internet — including the user's
  laptop — the app will load Three.js from the CDN and show the 3D
  view; the local copy was only for this test and is NOT in the zip.
- The .bat file and the app were NOT run on a real Windows machine
  (none here). The batch file was reviewed line by line, and the
  pinned packages were installed and run on Linux. If Windows still
  errors, send install.log (from the app folder).
- Voice transcription and spoken answers need internet. Google's free
  TTS can rate-limit (429) — if it does, the written answer is still
  shown. The live Tamil/Hindi voice round-trip was NOT verified here
  (gTTS 429); the auto-detect selection logic was verified with canned
  transcripts.
- The downloadable summary PDF is in English only (the PDF font cannot
  render Tamil / Hindi / Telugu script); the summary shown in the app
  is in the chosen language. The doctor-sharing questions stay English.
- Reminders: the in-app list, "Due now" banner and "Check now" work
  while the app is open. Streamlit cannot send phone notifications by
  itself — a phone alert needs the .ics imported into Google Calendar
  / Outlook.
- The trend rule "Normal → Normal = Unchanged" is a deliberate choice,
  so small normal-range drift is never labelled Worsened. For word
  findings the trend is by status: Present → Normal = Improved,
  Normal → Present = Worsened, same value = Unchanged, any other
  change = Changed.
- Tesseract was wiped from this VM by a system replacement during the
  Pro 5 build (reinstalled — tesseract 5.3.4 — before the final test
  run, and the full suite was then re-run to ALL PASS). If Tesseract
  goes missing again on another machine, the OCR fixtures (T1–T3) and
  the AppTest clean-lab image cannot run; text PDFs still work without
  it.

---

# MediScan AI — Aurora Pro 4 — Tests run (6 Dec 2026, Python 3.12, Linux)

## What was tested and the results (Pro 4)

Run: `python tests/run_checks.py` and `python tests/test_app.py` in the
project folder, plus a live server + Playwright screenshot run.

**T1 clean scanned image: 10/10** — all 10 fixture parameters correct
(Hemoglobin 16.8 Normal, FBG 105 High, RBG 130 Normal, Total Chol 230
High, HDL 45 Normal, LDL 145 High, Creatinine 1.4 High, WBC 12.5 High,
Platelet 380 Normal, Vitamin D 15 Low).

**T2 mixed PDF (embedded header + scanned table): 10/10.**

**T3 faint text image: 10/10** (the old bar was 8/10).

**T4 Indian-number parser cases: 9/9** — unchanged from Pro 3 (Platelet
1,45,000 cells/cumm → 145 Low; 2.8 Lakhs/cumm → 280 Normal; WBC 0.09
Lakhs/cumm → 9.0 Normal; WBC 7,200 cells/uL → 7.2 Normal; Platelet 2.5
lakh/uL → 250 Normal; Hemoglobin "12.0-15.5 13.5 g/dL" → 13.5 Normal;
Hemoglobin 13.5 g/dL → 13.5 Normal; Total Cholesterol 230 → High;
Platelet 380 10^3/uL → 380 Normal).

**T5 plain text PDF regression: 10/10.**

**T6 the user's postprandial PDF: PASS** — exactly 1 numeric parameter:
Postprandial Blood Sugar 198 mg/dL → High, reference "0–139 mg/dL",
with the note "140–199 mg/dL is the prediabetes range (impaired glucose
tolerance…)". No false Fasting Blood Glucose row from the notes line.
Qualitative: Urine Glucose +1 → Present, Urine Ketone Bodies Absent →
Normal.

**T7 parser edge cases: 6/6** — unchanged from Pro 3.

**T11 Pro 4 new tests: 44 numeric rows + 10 alias-confusion negatives
+ 12 qualitative rows — ALL PASS.** Every new alias parses to the right
value and status, including both forms of the five differentials
(Neutrophils 55 % Normal and 3.5 10^3/uL Normal; 3500 cells/uL → 3.5
Normal; Lymphocytes 0.8 10^3/uL Low), both Magnesium forms (1.9 mg/dL
Normal, 1.6 mEq/L Normal), Troponin I "<0.04" → 0.04 Normal, Urine
Specific Gravity 1.020 Normal / 1.035 High, Urine pH 6.0 Normal, and
Total T4 in both "ug/dL" and "µg/dL". The negatives prove the guards
work: "Free T3" is not read as Total T3, "hs-CRP" is not read as CRP,
"T3 Uptake" is not read as Total T3, "Blood Urea Nitrogen" is not read
as Urea, "Mean Corpuscular Hemoglobin Concentration" is not read as MCH,
"Free PSA" is not read as PSA, "NT-proBNP" is not read as BNP, "RDW-SD"
is not read as RDW, and "Total Iron Binding Capacity" is not read as
Serum Iron. Qualitative: Urine Protein Trace → Normal but +1 / 1+ →
Present; Urine Nitrites Positive → Present; Urobilinogen Normal →
Normal but +1 → Present; Urine Glucose Trace → Present (Trace is only
normal for protein and urobilinogen).

**T12 decimal commas: PASS** — "Hemoglobin 13,5" → 13.5 Normal,
"Vitamin D 25,5" → 25.5 Normal, "Creatinine 1,25" → 1.25 Normal,
"Platelet Count 12,500 cells/cumm" → 12.5 Low (thousands grouping),
"2.5 lakh/uL" → 250 Normal and "7,200 cells/uL" → 7.2 Normal (still
correct). Direct checks: _to_float("5,6") = 5.6, ("1,25") = 1.25,
("0,04") = 0.04, ("12,500") = 12500, ("1,45,000") = 145000;
_parse_range("5,6-7,8") = 5.6–7.8 and ("4,000-11,000") = 4000–11000.

**T13 qualitative findings inside the analyses: PASS.**
(a) Compare: Urine Glucose Present→Absent = Improved, Urine Ketone
Bodies Absent→Absent = Unchanged, Urine Protein +1→Trace = Improved
(status-based: Present→Normal), Urine Blood +1→+2 = Changed;
improved=2, unchanged=2, worsened=0. (b) Health summary: one report
with 1 numeric + 4 qualitative findings gives total_parameters=5 with
3 flagged (Glucose, Protein, Blood); two reports give total=5 with 1
flagged (Blood +2 still Present), and the summary line reads "Urine
Glucose changed from +1 (2026-12-05) to Absent (2026-12-06), currently
Normal." (c) Doctor prep: 3 flagged, "Other findings: 4" in the
summary, "Urine Glucose: +1" listed. (d) History: parameters_detected
= 5 for each report (1 numeric + 4 qualitative).

**T8 reminders: 5/5** — unchanged from Pro 3. **T9 MediX multilingual
replies: PASS** — unchanged. **T10 voice auto-detect: PASS (canned) +
honest SKIP (live)** — same as Pro 3 (gTTS 429 from this VM).

**RANGES count: 57 single-form + 6 dual-form = 63 numeric tests**
(27 in Pro 3 + 36 new). Qualitative findings: 8 (2 in Pro 3 + 6 new).

**Synthetic multi-panel report (tests/fixtures/multi_panel_pro4.pdf):
38 numeric + 8 qualitative, exactly as designed** — one test from every
new group (differentials %, MCV, Free T4, ESR, Ferritin, Chloride, GGT,
BUN, Urine pH, Urine Protein Trace) plus decimal-comma rows ("Vitamin D
25,5", "Hemoglobin 13,5"). Detected: all 38 numeric (flagged High: CRP
12 mg/L, ESR 35 mm/hr, Ferritin 450 ng/mL; Vitamin D 25.5 Normal,
Hemoglobin 13.5 Normal) and all 8 qualitative (Protein +1 Present, the
rest Normal). Run end-to-end through the app (see AppTest below).

**AppTest: PASS** — app loads with no exceptions; clean lab uploads and
analyzes to 10 parameters with correct statuses and a rendered results
dataframe; the multi-panel PDF uploads to 38 numeric + 8 qualitative
with CRP/ESR/Ferritin High and decimal commas correct; the postprandial
PDF uploads to PPBS 198 High + prediabetes note + both urine findings;
the compare page renders with the two saved reports.

**Live server + screenshots: PASS** — `streamlit run app.py` serves HTTP
200. Playwright uploaded the multi-panel PDF and the postprandial PDF in
the running app: results page shows "Analysis complete — 38
parameter(s) + 8 other finding(s) detected." with clean values (55, 30,
13.2 — no 198.000000 wart) and the "Other findings" table (Urine
Protein +1 Present in red, the rest Normal in green) — see
MediScan_Pro4_Results.png, MediScan_Pro4_Results_Table.png and
MediScan_Pro4_Other_Findings.png; the compare page shows the
qualitative change (Urine Glucose Absent → +1 = Worsened, Urine Ketone
Bodies Absent → Absent = Unchanged; "Parameters compared: 2") — see
MediScan_Pro4_Compare.png. All four screenshots were read back and the
layout verified; no layout problems found.

## Real bugs caught by testing Pro 4 (fixed before packaging)
1. **Dual-range unit lookup was case-sensitive**: Magnesium 1.9 mg/dL
   came back "Check unit" because the normalised unit "mg/dl" did not
   match the DUAL_RANGES key "mg/dL" (same for "10^3/ul" vs "10^3/uL").
   The lookup now normalises both sides and keeps the original key for
   display; the same fix was applied to the trend comparison.
2. **"Mean Corpuscular Hemoglobin Concentration" was also read as
   Hemoglobin 34 High**: the word "hemoglobin" inside the MCHC/MCH name
   matched the Hemoglobin alias. Hemoglobin now excludes lines
   containing "mean corpuscular", "glycated" or "glycosylated" — which
   also fixes "Glycated Hemoglobin 5.4%" being read as Hemoglobin 5.4
   Low instead of HbA1c 5.4 Normal. Serum Albumin now excludes "urine
   albumin" / "albumin in urine" lines, so a quantitative urine albumin
   is skipped rather than misread as serum Albumin.
3. **Qualitative trend for +1 → Trace**: the first version called it
   "Changed"; the trend is by status (Present → Normal), so protein +1
   → Trace is "Improved" and only same-status changes (+1 → +2) are
   "Changed". Documented in modules/features.py.

## Not added (could not verify a range)
- **Quantitative urine protein / microalbumin** (a number in mg/dL or
  mg/24h, e.g. "Urine Protein 25 mg/dL"): no single standard adult
  range could be verified from MedlinePlus / Medscape-StatPearls /
  Apollo / Lupin for a spot urine protein number, so it is deliberately
  NOT parsed — a numeric urine-albumin row is skipped rather than
  misread as serum Albumin. Word results (Trace / +1 / Negative) are
  parsed as Urine Protein.
- **Bare "pH" as Urine pH**: a line that only says "pH 6.0" with no
  "urine" in it is not claimed, because the same label appears in blood
  gas reports (pH 7.40) and would be misattributed. "Urine pH",
  "Urinary pH" and "pH (Urine)" are recognised.
- **"Pus Cells 2-3 /hpf"**: a count per high-power field, not a word
  result — the qualitative extractor skips it (a "Pus Cells: Nil" line
  is recognised as Urine Leukocytes Normal).

## Honest limits (unchanged from Pro 3, plus Pro 4 notes)
- The .bat file and the app were NOT run on a real Windows machine (none
  here). The batch file was reviewed line by line, and the pinned packages
  were installed and run on Linux. If Windows still errors, send
  install.log (from the app folder).
- Voice transcription and spoken answers need internet. Google's free TTS
  can rate-limit (429) — if it does, the written answer is still shown.
  The live Tamil/Hindi voice round-trip was NOT verified here (gTTS 429);
  the auto-detect selection logic was verified with canned transcripts.
- PDF headings are in English only (the PDF font cannot render Tamil /
  Hindi / Telugu script); the app interface itself is translated.
- Reminders: the in-app list, "Due now" banner and "Check now" work while
  the app is open. Streamlit cannot send phone notifications by itself —
  a phone alert needs the .ics imported into Google Calendar / Outlook.
- The trend rule "Normal → Normal = Unchanged" is a deliberate choice, so
  small normal-range drift is never labelled Worsened. For word findings
  the trend is by status: Present → Normal = Improved, Normal → Present
  = Worsened, same value = Unchanged, any other change = Changed.
- Tesseract was wiped from this VM by a system replacement during the
  Pro 4 build (the cell's OS-intent replay reinstalled it — tesseract
  5.3.4 — before the final test run, and the full suite was then re-run
  to ALL PASS). If Tesseract goes missing again on another machine, the
  OCR fixtures (T1–T3) and the AppTest clean-lab image cannot run;
  text PDFs still work without it.

---

# MediScan AI — Aurora Pro 3 — Tests run (5 Dec 2026, Python 3.12, Linux)

## What was tested and the results (Pro 3)

Run: `python tests/run_checks.py` and `python tests/test_app.py` in the
project folder, plus a live server + Playwright screenshot run.

**T1 clean scanned image: 10/10** — all 10 fixture parameters correct
(Hemoglobin 16.8 Normal, FBG 105 High, RBG 130 Normal, Total Chol 230
High, HDL 45 Normal, LDL 145 High, Creatinine 1.4 High, WBC 12.5 High,
Platelet 380 Normal, Vitamin D 15 Low).

**T2 mixed PDF (embedded header + scanned table): 10/10.**

**T3 faint text image: 10/10** (the old bar was 8/10).

**T4 Indian-number parser cases: 9/9** — Platelet 1,45,000 cells/cumm →
145 Low; 2.8 Lakhs/cumm → 280 Normal; WBC 0.09 Lakhs/cumm → 9.0 Normal;
WBC 7,200 cells/uL → 7.2 Normal; Platelet 2.5 lakh/uL → 250 Normal;
Hemoglobin "12.0-15.5 13.5 g/dL" → 13.5 Normal; Hemoglobin 13.5 g/dL →
13.5 Normal; Total Cholesterol 230 → High; Platelet 380 10^3/uL → 380
Normal.

**T5 plain text PDF regression: 10/10.**

**T6 the user's postprandial PDF: PASS** — exactly 1 numeric parameter:
Postprandial Blood Sugar 198 mg/dL → High, reference "0–139 mg/dL",
with the note "140–199 mg/dL is the prediabetes range (impaired glucose
tolerance…)". No false Fasting Blood Glucose row from the notes line.
Qualitative: Urine Glucose +1 → Present, Urine Ketone Bodies Absent →
Normal.

**T7 parser edge cases: 6/6** — the heading "1. Postprandial Blood
Glucose (2 Hours After Meal)" yields no value; "(PPBS, 2 hrs) 198 mg/dL"
→ 198; the wrapped row "(PPBS, 2 … 198 …" → 198; "2. Postprandial Urine
Sugar Analysis" yields nothing; the Recommendation line mentioning
"Fasting Blood Sugar (Before Eat)" yields no false FBG row; the Finding
line "(198 mg/dL)" yields no duplicate PPBS row.

**T8 reminders: 5/5** — (a) 12h↔24h conversion, 15 edge cases incl.
12 AM → 00:00, 12 PM → 12:00, 1 PM → 13:00; (b) due-now at 10:00 finds
a past once-reminder, a daily repeat and a weekly repeat on the right
weekday, and NOT a reminder due at 23:00 or a weekly repeat on the wrong
weekday; (c) .ics for a daily repeat with a 15-min alarm contains
RRULE:FREQ=DAILY and TRIGGER:-PT15M; (d) .ics for a weekly repeat
contains RRULE:FREQ=WEEKLY;BYDAY=SA and TRIGGER:-PT0M; (e) old-style
reminders (no repeat/alarm) default to Once / at the time with no RRULE.

**T9 MediX multilingual replies: PASS** — all 6 topics × 4 languages
(hemoglobin, glucose, cholesterol, medicine, emergency, default) answer
in the right script, "my report" lists values in Tamil/Hindi/Telugu/
English, and the English replies are byte-identical to Pro 2.

**T10 voice auto-detect: PASS (canned) + honest SKIP (live)** — script
detection (Tamil/Devanagari/Telugu/Latin) correct; with mocked Google
STT, a Tamil transcript is detected as Tamil even when the English
transcript has higher confidence (0.95), Hindi likewise, Latin-only
transcripts fall back to highest confidence, and no transcript anywhere
raises a clear RuntimeError instead of crashing. The live end-to-end
test (gTTS Tamil audio → auto-detect) could NOT run: gTTS returns HTTP
429 (Too Many Requests) from this VM, twice, even after a retry — the
Google STT endpoint itself was verified reachable (a silence probe
returns UnknownValueError, not a network error). So the live round-trip
is unverified here; the selection logic is covered by the canned tests.

**AppTest: PASS** — app loads with no exceptions; clean lab uploads and
analyzes to 10 parameters with correct statuses and a rendered results
dataframe; the postprandial PDF uploads to PPBS 198 High + prediabetes
note + both urine findings in session state.

**Live server + screenshots: PASS** — `streamlit run app.py` serves HTTP
200. Playwright uploaded the postprandial PDF in the running app:
results page shows PPBS 198 High (red) + prediabetes note + "Other
findings" table (Urine Glucose +1 Present in red, Urine Ketone Bodies
Absent Normal in green) — see MediScan_Pro3_Results.png. Reminders page
shows the AM/PM picker (Hour 9 / Minute 00 / AM), Repeat and "Alert me"
dropdowns and the "Check now" button — see MediScan_Pro3_Reminders.png.
Both screenshots were read back and the layout verified.

## Real bugs caught by testing Pro 3 (fixed before packaging)
1. **Aurora OCR was weaker than the 4 Dec fixed reader**: faint text read
   0/10 and the mixed PDF misread rows (Hemoglobin 105, FBG missing).
   Ported the proven pipeline (grayscale / Otsu / adaptive variants × PSM
   modes, 5× page render, rotation retry). All fixtures now read 10/10.
2. **Platelet 380 read as 0.38**: Tesseract reads "10^3" as "10*3", so
   the unit was detected as bare "/uL" and the raw-counts branch divided
   by 1000. The 10^N patterns now accept ^, * and x, the unit is
   normalised to "10^3/uL", and a bare "/uL" is never divided.
3. **"12.0-15.5 13.5 g/dL" read as -15.5**: the range hyphen was swallowed
   into a signed number token. A "-15.5" directly after a digit is now
   skipped as a range end.
4. **"2.8 Lakhs/cumm" read as 2.8 / Check unit**: "Lakhs/cumm" was not a
   recognised unit. It now is (→ 280 Normal).
5. **Sidebar unreadable in screenshots**: the Aurora folder had no
   `.streamlit/config.toml`, so the sidebar rendered near-black text on
   the dark sidebar. The theme file (base dark) is now included and the
   sidebar CSS forces light text as well. Verified in the screenshots.

## Honest limits (unchanged from Pro 2, plus Pro 3 notes)
- The .bat file and the app were NOT run on a real Windows machine (none
  here). The batch file was reviewed line by line, and the pinned packages
  were installed and run on Linux. If Windows still errors, send
  install.log (from the app folder).
- Voice transcription and spoken answers need internet. Google's free TTS
  can rate-limit (429) — if it does, the written answer is still shown.
  The live Tamil/Hindi voice round-trip was NOT verified here (gTTS 429);
  the auto-detect selection logic was verified with canned transcripts.
- PDF headings are in English only (the PDF font cannot render Tamil /
  Hindi / Telugu script); the app interface itself is translated.
- Reminders: the in-app list, "Due now" banner and "Check now" work while
  the app is open. Streamlit cannot send phone notifications by itself —
  a phone alert needs the .ics imported into Google Calendar / Outlook.
- The trend rule "Normal → Normal = Unchanged" is a deliberate choice, so
  small normal-range drift is never labelled Worsened.

---

## Pro 2 — Tests run (5 Dec 2026, Python 3.12, Linux)

## What was tested and the results

**Synthetic reports:** two text PDFs built with ReportLab — "Blood test Jan"
(Hb 12.0, Fasting Glucose 95, Total Cholesterol 210, Creatinine 1.0) and
"Blood test Mar" (Hb 13.5, Fasting Glucose 110, Total Cholesterol 180,
Creatinine 1.1). Both parsed 4/4 parameters correctly.

**1. Compare Reports** — Jan vs Mar: Cholesterol Improved (210 High → 180
Normal), Fasting Glucose Worsened (95 Normal → 110 High), Hemoglobin and
Creatinine Unchanged (both stayed Normal). Edge cases checked: High→High
moving toward range = Improved, away = Worsened, "Check unit" = "—".
*Bug caught and fixed during testing:* the first version called a small
drift inside the normal range "Worsened" (it measured distance from the
range midpoint). Normal→Normal is now always "Unchanged".

**2. Patient Dashboard** — profile save/read round-trip (name, age, sex,
blood group, conditions, allergies, doctor) verified in SQLite.

**3. AI Health Summary** — summary across both reports: 1 flagged value
(Fasting Blood Glucose, High). PDF generated and read back: 1 page,
contains the flagged value and the "Health Summary" title.

**4. Doctor Sharing** — pack PDF generated (2 pages, contains "Doctor",
flagged values, "Questions"), 6 visit questions generated.

**5. Reminders** — add / list / mark done / delete all work in SQLite;
.ics file contains BEGIN:VCALENDAR, the title and DTSTART:20261206T090000.

**6. Multilingual** — all 31 UI keys have a translation in all 4 languages
(English, Tamil, Hindi, Telugu); e.g. compare/ta = அறிக்கைகளை ஒப்பிடுக,
reminders/hi = अनुस्मारक, summary/te = ఆరోగ్య సారాంశం.

**7. MediX Voice** — empty recording → clear error; unreadable recording →
clear error (no traceback); empty text to speak → clear error.
gTTS live test returned HTTP 429 (Google's free speech service rate-limited
this shared machine's IP). The app now catches that and shows a plain
"speech service is busy, try again in a minute" message instead of an error.

**Crash regression** — with Tesseract hidden from PATH, a scanned image now
raises a clear RuntimeError ("Tesseract OCR is not installed...") instead of
the old confusing TypeError; text PDFs still extract fine without Tesseract.

**AppTest (Streamlit 1.41)** — the app loads with no exceptions; all 10
pages render; switching the language to Tamil, Hindi and Telugu and opening
Dashboard and Compare renders without exceptions; download buttons present
on Summary (PDF + text) and Doctor (PDF + text + CSV).

**Live server** — `streamlit run app.py` serves HTTP 200, no errors in the log.

## Real bug caught by testing (fixed before packaging)
Streamlit 1.41's pyarrow needs NumPy 2. The first pinned set used
numpy 1.26.4, and every `st.dataframe` call crashed with
"pyarrow requires NumPy 2.0 or newer". Fixed: numpy is now pinned to 2.2.4
and the full test suite was re-run after the change.

## Honest limits
- The .bat file and the app were NOT run on a real Windows machine (none
  here). The batch file was reviewed line by line, and the pinned packages
  were installed and run on Linux. If Windows still errors, send
  install.log (from the app folder).
- Voice transcription and spoken answers need internet. Google's free TTS
  can rate-limit (429) — if it does, the written answer is still shown.
- PDF headings are in English only (the PDF font cannot render Tamil /
  Hindi / Telugu script); the app interface itself is translated.
- The trend rule "Normal → Normal = Unchanged" is a deliberate choice, so
  small normal-range drift is never labelled Worsened.

---

## Pro 2.1 — Indian-number OCR fix (5 Dec 2026, evening)

**The bug (reported by the user with photos of demo_health_report.pdf):**
- Total WBC count 7,200 cells/uL read as 7200 and flagged High, reference
  range shown as "000-11" instead of 4,000-11,000.
- Platelet count 2.5 lakh/uL read as 2.5 and flagged Low.
- Indian grouping "1,45,000" read as 1.0.
Root causes in modules/report_parser.py: NUMBER_RE only accepted Western
comma groups (",ddd"); RANGE_RE could not see commas, so "4,000-11,000"
matched as "000-11"; "lakh" was not a known unit, so no scaling happened;
"cells/uL" was not a known unit either.

**The fix:** numbers are now parsed by stripping commas from the token
(1,45,000 = 145000); ranges accept commas with a lookbehind that blocks
"000-11" inside "4,000-11,000"; lakh/lac/crore/million/thousand and
cells-per-uL are recognised and cell counts (WBC, Platelet, RBC) are
converted to the analyser's canonical scale (10^3/uL, 10^6/uL for RBC),
scaling the reference range by the same factor. Original value/unit are
kept as reported_value / reported_unit.

**Verified on the demo report (10/10 correct):** Hemoglobin 14.2 Normal,
WBC 7.2 Normal (ref 4-11), Platelet 250 Normal (ref 150-450), Fasting
Glucose 96 Normal, HbA1c 5.4 Normal, Cholesterol 188 Normal, HDL 48
Normal, LDL 112 High, Triglycerides 138 Normal, Creatinine 0.9 Normal.

**15 unit cases pass**, including: WBC 11,500 cells/uL -> 11.5 High;
Platelet 1,45,000 /uL -> 145 Low; Platelet 2,50,000 cells/cumm -> 250
Normal; RBC 45,00,000 /uL -> 4.5 Normal; FBG "1,10 mg/dL" -> 110 High.
Also fixed while here: TSH unit "uIU/mL" is now recognised.
Regression: earlier Jan/Mar synthetic reports still parse 4/4 and the
compare result is unchanged (improved=1, worsened=1, unchanged=2).
AppTest: all 10 pages render, no exceptions. Live server: HTTP 200.

---

## Pro 2.2 — Built-in reference ranges (5 Dec 2026, evening)

**The request (user, after rejecting the Pro 2.1 fix):** do not take the
reference range from the report at all. Research standard adult reference
ranges from the internet, build them into the app, and judge only the
uploaded test results against those defaults.

**What changed:** modules/analyzer.py now carries 26 built-in standard
adult ranges (RANGES) and analyze_parameters() always uses them — for the
Low/Normal/High flag AND for the range shown in the results. The printed
range from the report (reported_reference_range) is ignored completely.
Sources: MedlinePlus (CBC), Medscape "Lab Values, Normal Adult" and
StatPearls "Adult Lab Normals" (electrolytes, liver, calcium, albumin,
protein), Apollo 24|7 and Lupin Diagnostics (Indian lab ranges for
glucose, HbA1c, lipids, kidney, liver, electrolytes), medicoinfo.org
(urea, HbA1c). Where male/female ranges differ, one combined adult range
covering both is used. Full table + source links: REFERENCE_RANGES.md.

**Ranges corrected against the sources:** WBC 4.0-11.0 -> 4.5-11.0
(MedlinePlus 4,500-11,000); RBC 4.0-6.0 -> 4.2-6.2 (MedlinePlus male
4.6-6.2, female 4.2-5.4); Urea 15-40 -> 15-45 (serum urea 15-45).
Platelet kept at 150-450 (MedlinePlus says 400 top, Indian labs say 450).

**10 new tests added** (parser aliases + analyzer ranges): ALT (SGPT)
7-56 U/L, AST (SGOT) 10-40 U/L, Total Bilirubin 0.1-1.2 mg/dL, Albumin
3.5-5.0 g/dL, Total Protein 6.4-8.3 g/dL, ALP 44-147 U/L, Sodium 135-145
mEq/L, Potassium 3.5-5.0 mEq/L, Calcium 8.5-10.5 mg/dL, Uric Acid
3.0-7.0 mg/dL. Sodium/Potassium accept mmol/L as well as mEq/L (same
number for monovalent ions, so no "Check unit"). Guards so "Direct
bilirubin" is not read as Total Bilirubin, "Ionized calcium" is not read
as Calcium, and an Albumin/Creatinine ratio is not read as Albumin.

**Verified:** demo report now reads 11/11 (ALT 24 Normal added) and every
shown range is the built-in default — Hemoglobin shows "12–17.5 g/dL"
(not the printed 13.0-17.0), WBC shows "4.5–11 10^3/uL", Creatinine shows
"0.6–1.3 mg/dL" (not the printed 0.7-1.3). Proof the printed range is
ignored: Hemoglobin 12.5 with a printed range of 13.0-17.0 is Normal
against the default 12-17.5. New-test cases: AST 55 High / 22 Normal,
Bilirubin 1.8 High, Albumin 3.2 Low, Sodium 150 High / 140 Normal (both
mmol/L and mEq/L), Potassium 3.2 Low, Calcium 11.2 High, ALP 200 High,
Uric Acid 8.1 High, Total Protein 5.9 Low, "Direct bilirubin" correctly
skipped. Pro 2.1 Indian-number cases still pass (WBC 7,200 -> 7.2 Normal,
Platelet 2.5 lakh -> 250 Normal). Regression: Jan/Mar compare still
improved=1/worsened=1/unchanged=2; AppTest all 10 pages, no exceptions;
live server HTTP 200.

**Honest limits:** standard ranges vary slightly by laboratory, age and
sex — the app uses one combined adult range per test and says so in the
About page and in REFERENCE_RANGES.md. The .bat was not run on real
Windows (same limit as before).
