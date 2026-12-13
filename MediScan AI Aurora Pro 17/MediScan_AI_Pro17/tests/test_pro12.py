"""Pro 12 checks for MediScan AI Aurora Pro 12.

Usage:
    python tests/test_pro12.py [project_dir]
Default project_dir is the parent of this tests/ folder.
Exit code 0 when every check passes.

Covers:
  T40  health-summary PDF with a qualitative word finding: the
       12 Dec 2026 crash (ValueError: too many values to unpack) —
       a qualitative "latest" is a 5-tuple (date, value, unit,
       status, reference) while numeric is a 4-tuple. The PDF must
       build, show "normally Absent", and colour Present red.
  T41  MediX key from the environment (Streamlit Secrets on Cloud,
       bridged by app.py as MEDIX_API_KEY) wins over the .medix_key
       file, and medix_key_source() reports where the key came from,
       so Settings can say whether it survives a Cloud restart.
  T42  the "bad-request" message (Google HTTP 400) points at the
       Google Cloud Console API-restrictions fix in all four
       languages, not just "check the key was copied whole".
"""
import os
import sys
import tempfile
from pathlib import Path

PROJECT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(PROJECT))

import modules.agent as agent  # noqa: E402
from modules.features import build_health_summary  # noqa: E402
from modules.pdf_report import _STATUS_BG, create_health_summary_pdf  # noqa: E402


def _pdf_text(pdf_bytes):
    try:
        import fitz  # PyMuPDF, a project dependency
    except ImportError:
        return ""
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        return "\n".join(page.get_text() for page in doc)


def main():
    all_ok = True

    # ---- T40: health-summary PDF with a qualitative finding ----
    ok = True
    history = [{
        "created_at": "2026-12-12 20:56:00",
        "label": "Report 1",
        "results": [
            {"parameter": "Fasting Blood Glucose", "value": 108,
             "unit": "mg/dL", "status": "Slightly High"},
            {"parameter": "LDL Cholesterol", "value": 121,
             "unit": "mg/dL", "status": "High"},
            {"parameter": "Postprandial Blood Sugar", "value": 198,
             "unit": "mg/dL", "status": "High"},
        ],
        "qualitative": [
            {"parameter": "Urine Glucose", "value_text": "+1",
             "status": "Present", "reference": "Absent"},
            {"parameter": "Urine Protein", "value_text": "Absent",
             "status": "Normal", "reference": "Absent"},
        ],
    }]
    profile = {"name": "Test Patient"}
    summary = build_health_summary(profile, history, "en")
    try:
        pdf = create_health_summary_pdf(profile, summary)
    except Exception as exc:  # the 12 Dec crash
        ok = False
        print(f"  T40 create_health_summary_pdf raised {type(exc).__name__}: {exc}")
        pdf = b""
    if ok:
        if not pdf.startswith(b"%PDF"):
            ok = False
            print("  T40 output is not a PDF")
        text = _pdf_text(pdf)
        if text:
            for want in ("Urine Glucose", "+1", "normally Absent", "Present",
                         "Fasting Blood Glucose", "108"):
                if want not in text:
                    ok = False
                    print(f"  T40 PDF text missing {want!r}")
    if _STATUS_BG.get("Present") != "#DC2626":
        ok = False
        print(f"  T40 Present status colour {_STATUS_BG.get('Present')}, want #DC2626")
    # Qualitative-only and empty histories must build too.
    for label, hist in (
        ("qualitative-only", [{"created_at": "2026-12-12 20:56:00", "label": "R",
                               "results": [], "qualitative": history[0]["qualitative"]}]),
        ("empty", []),
    ):
        try:
            create_health_summary_pdf(profile, build_health_summary(profile, hist, "en"))
        except Exception as exc:
            ok = False
            print(f"  T40 {label} history raised {type(exc).__name__}: {exc}")
    print(f"[{'PASS' if ok else 'FAIL'}] T40 health-summary PDF with qualitative findings")
    all_ok &= ok

    # ---- T41: key from environment (Streamlit Secrets) wins ----
    ok = True
    tmp = Path(tempfile.mkdtemp()) / ".medix_key"
    old_key_file = agent._KEY_FILE
    old_env = os.environ.pop("MEDIX_API_KEY", None)
    try:
        agent._KEY_FILE = tmp
        if agent.load_medix_key() != "" or agent.medix_key_source() != "":
            ok = False
            print("  T41 no key anywhere should load as empty")
        agent.save_medix_key("file-key-123")
        if agent.load_medix_key() != "file-key-123" or agent.medix_key_source() != "file":
            ok = False
            print("  T41 file key should load with source 'file'")
        os.environ["MEDIX_API_KEY"] = '  "secrets-key-456"  '
        if agent.load_medix_key() != "secrets-key-456" or agent.medix_key_source() != "secrets":
            ok = False
            print("  T41 environment key should win (cleaned) with source 'secrets'")
        os.environ["MEDIX_API_KEY"] = "   "
        if agent.load_medix_key() != "file-key-123" or agent.medix_key_source() != "file":
            ok = False
            print("  T41 blank environment key should fall back to the file")
        del os.environ["MEDIX_API_KEY"]
        agent.clear_medix_key()
        if agent.load_medix_key() != "" or agent.key_is_set():
            ok = False
            print("  T41 cleared key should load as empty")
    finally:
        agent._KEY_FILE = old_key_file
        os.environ.pop("MEDIX_API_KEY", None)
        if old_env is not None:
            os.environ["MEDIX_API_KEY"] = old_env
    print(f"[{'PASS' if ok else 'FAIL'}] T41 MediX key from Secrets/environment wins over file")
    all_ok &= ok

    # ---- T42: bad-request guidance in all four languages ----
    ok = True
    for lang in ("en", "ta", "hi", "te"):
        msg = agent.llm_error_message("bad-request", lang)
        if "Gemini API" not in msg or "API restrictions" not in msg:
            ok = False
            print(f"  T42 {lang} bad-request message lacks the console fix: {msg[:80]}...")
    print(f"[{'PASS' if ok else 'FAIL'}] T42 bad-request message names the API-restrictions fix")
    all_ok &= ok

    print("ALL PASS" if all_ok else "FAILURES PRESENT")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
