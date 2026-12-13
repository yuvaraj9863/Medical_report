"""Pro 14 checks for MediScan AI Aurora Pro 14.

Usage:
    python tests/test_pro14.py [project_dir]
Default project_dir is the parent of this tests/ folder.
Exit code 0 when every check passes.

Covers:
  T44  PM voice reminders (13 Dec 2026 photo: "set reminder for
       medicine sugar medicine at 5:00 p.m." created tomorrow
       5:00 AM). Two stacked causes: (1) the English 12-hour
       pattern matched only bare "pm", not the dotted "p.m." that
       voice transcription produces; (2) the multilingual extractor
       claimed any bare "H:MM" first, so even "5:00 pm" became
       05:00. Dotted meridiem, dotted minutes, bare pm with
       minutes, 12:30 p.m./a.m., 24-hour and Tamil period times
       must all parse to the right half of the day, with the
       meridiem stripped from the title.
"""
import sys
from datetime import datetime
from pathlib import Path

PROJECT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(PROJECT))

from modules.agent import parse_reminder_command  # noqa: E402

NOW = datetime(2026, 12, 13, 12, 47)  # Sunday lunchtime, as in the photo


def main():
    all_ok = True

    # ---- T44: PM reminders land in the evening ----
    ok = True
    cases = [
        # (command, want time24, want date, want moved, title must not contain)
        ("set reminder for medicine sugar medicine at 5:00 p.m.",
         "17:00", "2026-12-13", False, "p.m"),
        ("set reminder for medicine at 5 p.m",
         "17:00", "2026-12-13", False, "p.m"),
        ("set reminder for medicine at 5:00 pm",
         "17:00", "2026-12-13", False, "pm"),
        ("set reminder for medicine at 9.00 p.m.",
         "21:00", "2026-12-13", False, "p.m"),
        ("set reminder for medicine at 8 pm",
         "20:00", "2026-12-13", False, "pm"),
        ("remind me to take tablet at 8:30 a.m.",
         "08:30", "2026-12-14", True, "a.m"),
        ("set reminder for medicine at 12:30 p.m.",
         "12:30", "2026-12-14", True, "p.m"),
        ("set reminder for medicine at 12:30 a.m.",
         "00:30", "2026-12-14", True, "a.m"),
        ("set reminder for medicine at 17:30",
         "17:30", "2026-12-13", False, "17:30"),
        ("remind me every day at 7:30 am to take my medicine",
         "07:30", "2026-12-14", True, "am"),
        ("மாலை 7:30 மணிக்கு மாத்திரை எடுக்க நினைவூட்டு",
         "19:30", "2026-12-13", False, "7:30"),
        ("காலை 8 மணிக்கு மாத்திரை எடுக்க நினைவூட்டு",
         "08:00", "2026-12-14", True, "8"),
    ]
    for text, want_time, want_date, want_moved, banned in cases:
        plan = parse_reminder_command(text, now=NOW)
        got = (plan.get("time24"), plan.get("date"),
               plan.get("moved_to_tomorrow"))
        if got != (want_time, want_date, want_moved) or plan.get("needs_time"):
            ok = False
            print(f"  T44 {text!r} -> {got}, want "
                  f"{(want_time, want_date, want_moved)}")
        if banned in plan.get("title", ""):
            ok = False
            print(f"  T44 {text!r} title still contains {banned!r}: "
                  f"{plan.get('title')!r}")
    # No time at all still asks one clarifying question, creates nothing.
    plan = parse_reminder_command("remind me to take medicine", now=NOW)
    if not plan.get("needs_time"):
        ok = False
        print("  T44 no-time command should need clarification")
    print(f"[{'PASS' if ok else 'FAIL'}] T44 PM voice reminders land in the evening")
    all_ok &= ok

    print("ALL PASS" if all_ok else "FAILURES PRESENT")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
