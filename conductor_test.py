#!/usr/bin/env python3
"""Tests for THE CONDUCTOR + the board's error budgets — the loops
upgrades (2026-12-25 research adoption): every conducted job logs a
PREDICTION line the daily sync can score against the outcome (PDSA),
and a day's findings beyond the fix_budget needle are OVERFLOW —
non-essential work freezes, nothing is silently queued (SRE error
budgets). Runs against scratch copies of the board; the real board is
never touched.
Run: python3 conductor_test.py — prints N/N passed, exit 0 if all pass.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = []


def check(label, condition, detail=""):
    RESULTS.append((label, bool(condition)))
    print(("PASS " if condition else "FAIL ") + label
          + ((" — " + detail) if detail and not condition else ""))


def run_script(folder, script, *arguments):
    proc = subprocess.run([sys.executable, os.path.join(folder, script)]
                          + list(arguments),
                          capture_output=True, text=True, timeout=60)
    return proc.returncode, proc.stdout + proc.stderr


def build_stage(folder):
    for name in ("conductor.py", "balance.py", "balance.json",
                 "tiers.json", "ferrari.json"):
        shutil.copy2(os.path.join(HERE, name), os.path.join(folder, name))


def read_board(folder):
    with open(os.path.join(folder, "balance.json"),
              encoding="utf-8") as handle:
        return json.load(handle)


def conduct_subject(folder, subject, *extra):
    """Run one subject conduct; return (code, out, last move)."""
    code, out = run_script(folder, "conductor.py", "build",
                           "--subject", subject, *extra)
    return code, out, read_board(folder)["moves"][-1]


def main():
    with tempfile.TemporaryDirectory() as folder:
        build_stage(folder)
        code, out = run_script(folder, "conductor.py", "build")
        board = read_board(folder)
        last = board["moves"][-1]
        check("conducted job logs a prediction line",
              code == 0 and last.get("conducted") == "build"
              and "tests pass" in last.get("prediction", ""), out[-200:])
        check("the mix itself is printed with its prediction",
              "prediction:" in out, out[-200:])
        code, out = run_script(folder, "conductor.py", "post")
        board = read_board(folder)
        check("a caution job class carries its own prediction",
              "gate" in board["moves"][-1].get("prediction", ""))
        code, out = run_script(folder, "conductor.py", "overflow", "10")
        check("findings within the fix budget: no freeze",
              code == 0 and "within fix budget" in out, out[-200:])
        code, out = run_script(folder, "conductor.py", "overflow", "90")
        check("findings beyond the budget: OVERFLOW and freeze",
              code == 1 and "OVERFLOW" in out and "FREEZES" in out,
              out[-200:])
        board = read_board(folder)
        recorded = [move for move in board["moves"]
                    if move.get("overflow_check", {}).get("frozen")]
        check("the overflow event is recorded on the board",
              len(recorded) == 1
              and recorded[0]["overflow_check"]["overflow"] == 65,
              str(board["moves"][-1]))
        code, out = run_script(folder, "balance.py", "show")
        check("both budgets ride the board as STANDARD faders",
              "audit_budget [STANDARD]" in out
              and "fix_budget [STANDARD]" in out, out[-300:])
        code, out, last = conduct_subject(folder, "cooper-return",
                                          "--speed", "fast")
        check("Ferrari: fast on an UNKNOWN subject logs a BRAKE event",
              code == 0 and last.get("brake", {}).get("subject")
              == "cooper-return" and "BRAKE" in out, out[-200:])
        check("Ferrari: the brake holds speed at the thorough cap",
              last["mix"]["speed"] == 40
              and last["brake"]["speed_set"] == 40, str(last))
        code, out, last = conduct_subject(
            folder, "figuredave-video-catalog", "--speed", "fast")
        check("Ferrari: fast on a KNOWN-DATABASE subject is allowed",
              code == 0 and "brake" not in last
              and last["mix"]["speed"] == 65
              and last.get("subject_status") == "KNOWN-DATABASE",
              str(last))
        code, out, last = conduct_subject(folder,
                                          "never-registered-thing")
        check("Ferrari: an unregistered subject is UNKNOWN, pulled "
              "thorough even without a fast request",
              last.get("subject_status") == "UNKNOWN"
              and last["mix"]["speed"] == 40 and "brake" not in last,
              str(last))
        code, out = run_script(folder, "balance.py", "set",
                               "fix_budget", "30")
        board = read_board(folder)
        check("a budget needle can be re-ruled on the board",
              board["faders"]["fix_budget"]["needle"] == 30, out[-200:])
    failed = [label for label, passed in RESULTS if not passed]
    print(str(len(RESULTS) - len(failed)) + "/" + str(len(RESULTS))
          + " passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
