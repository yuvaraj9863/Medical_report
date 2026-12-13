"""Pro 13 checks for MediScan AI Aurora Pro 13.

Usage:
    python tests/test_pro13.py [project_dir]
Default project_dir is the parent of this tests/ folder.
Exit code 0 when every check passes.

Covers:
  T43  login gate + Settings removal (13 Dec 2026 request: "Action
       should only be taken place after the registration and user
       login and remove the settings tab for mediX api key"):
       - PAGES has no "settings" and no page == "settings" branch;
       - the gate (login_required_note + st.stop()) sits before any
         data load (get_history) in app.py, so a logged-out visitor
         reaches no action and no data;
       - Demo mode wording is gone from app.py;
       - login_required_note exists in en/ta/hi/te;
       - MediX error messages no longer point at a Settings page;
       - registration + login still round-trip (the gate's way in),
         and a wrong password is refused.
"""
import sys
import tempfile
from pathlib import Path

PROJECT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(PROJECT))

import modules.agent as agent  # noqa: E402
import modules.database as db  # noqa: E402
from modules.auth import authenticate, register_user  # noqa: E402
from modules.i18n import t  # noqa: E402


def main():
    all_ok = True

    # ---- T43: login gate + Settings removal ----
    ok = True
    src = (PROJECT / "app.py").read_text(encoding="utf-8")

    pages_line = next((l for l in src.splitlines() if l.startswith("PAGES =")), "")
    pages_block = src[src.index("PAGES ="):src.index("PAGES =") + 300]
    if '"settings"' in pages_block:
        ok = False
        print("  T43 PAGES still contains settings")
    if 'page == "settings"' in src:
        ok = False
        print("  T43 settings page branch still present")
    if "medix_key_input" in src or "demo_mode_note" in src:
        ok = False
        print("  T43 key-input field or Demo mode note still in app.py")

    gate_at = src.find("login_required_note")
    stop_at = src.find("st.stop()", gate_at)
    data_at = src.find("get_history(user_id=")
    if gate_at == -1 or stop_at == -1:
        ok = False
        print("  T43 login gate (note + st.stop) not found")
    elif data_at != -1 and stop_at > data_at:
        ok = False
        print("  T43 gate stops after data load — logged-out data leak")
    if "_render_auth()" not in src:
        ok = False
        print("  T43 register/login form not rendered by the gate")

    for lang in ("en", "ta", "hi", "te"):
        note = t("login_required_note", lang)
        if not note or note == "login_required_note":
            ok = False
            print(f"  T43 login_required_note missing for {lang}")
    if "log in" not in t("login_required_note", "en").lower():
        ok = False
        print("  T43 English gate note does not mention logging in")

    for lang in ("en", "ta", "hi", "te"):
        msg = agent.llm_error_message("model-not-found", lang)
        if "Settings" in msg or "Test key" in msg:
            ok = False
            print(f"  T43 {lang} model-not-found still points at Settings")

    # Registration + login round-trip on a throwaway database: the
    # gate's only way in must work, and wrong passwords must fail.
    tmp = Path(tempfile.mkdtemp(prefix="mediscan_pro13_"))
    old_db = db.DB_PATH
    try:
        db.DB_PATH = tmp / "test.db"
        db.init_db()
        good, user = register_user("Gate Tester", "gate@example.com",
                                   "secret123", "secret123")
        if not good or not user or user.get("email") != "gate@example.com":
            ok = False
            print(f"  T43 registration failed: {user}")
        elif authenticate("gate@example.com", "secret123") is None:
            ok = False
            print("  T43 login with correct password refused")
        if authenticate("gate@example.com", "wrong-password") is not None:
            ok = False
            print("  T43 login with wrong password accepted")
    finally:
        db.DB_PATH = old_db

    print(f"[{'PASS' if ok else 'FAIL'}] T43 login gate before all actions; Settings page removed")
    all_ok &= ok

    print("ALL PASS" if all_ok else "FAILURES PRESENT")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
