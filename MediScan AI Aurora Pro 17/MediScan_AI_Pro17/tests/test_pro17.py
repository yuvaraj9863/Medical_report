"""Pro 17 checks for MediScan AI Aurora Pro 17.

Usage:
    python tests/test_pro17.py [project_dir]
Default project_dir is the parent of this tests/ folder.
Exit code 0 when every check passes.

Covers:
  T47  Previous UI restored (13 Dec 2026: Yuvaraj tried the Pro 15
       professional glass redesign and said "But I like the previous
       ui"). The visual system must be the Pro 14 Aurora Glass look
       again — aurora gradients, Space Grotesk/DM Sans, hero shimmer
       and orb, emoji brand, SYSTEM ONLINE, full-width login gate —
       while Pro 16 MediX knowledge + Google fetch stays intact and
       the login gate still stops before any data load.
"""
import sys
from pathlib import Path

PROJECT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(PROJECT))
APP = (PROJECT / "app.py").read_text(encoding="utf-8")
CONFIG = (PROJECT / ".streamlit" / "config.toml").read_text(encoding="utf-8")


def main():
    all_ok = True
    ok = True
    required = ["Space Grotesk", "DM Sans", "@keyframes shimmer",
                "@keyframes orb", "🧬 MediScan AI", "SYSTEM ONLINE",
                "Aurora Glass UI"]
    for token in required:
        if token not in APP:
            ok = False
            print(f"  T47 previous-UI token missing: {token!r}")
    banned = ["family=Inter", "st.columns([1, 1.6, 1])", "status-pill"]
    for token in banned:
        if token in APP:
            ok = False
            print(f"  T47 Pro 15 redesign token still present: {token!r}")
    if 'backgroundColor = "#0f172a"' not in CONFIG:
        ok = False
        print("  T47 theme not restored to the previous base")
    # Pro 16 MediX knowledge + Google fetch untouched by the revert.
    from modules.agent import fetch_details, google_fetch  # noqa: F401
    from modules.medix_knowledge import PARAMETER_INFO
    if len(PARAMETER_INFO) != 63 or "google_search" not in \
            (PROJECT / "modules" / "agent.py").read_text(encoding="utf-8"):
        ok = False
        print("  T47 Pro 16 MediX knowledge/Google fetch damaged")
    gate = APP.index("login_required_note")
    first_data = APP.index("get_history(", gate)
    if "st.stop()" not in APP[gate:first_data]:
        ok = False
        print("  T47 login gate no longer stops before data load")
    print(f"[{'PASS' if ok else 'FAIL'}] T47 previous Aurora Glass UI restored, Pro 16 intact")
    all_ok &= ok

    print("ALL PASS" if all_ok else "FAILURES PRESENT")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
