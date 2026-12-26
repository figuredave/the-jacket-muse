#!/usr/bin/env python3
"""Tests for regression.py — cases generate from a diary fixture, one
per firing, citations kept, unknown classes read NOT-RUN (never a
fabricated checker), and the runner reports coverage honestly."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, "regression.py")
RESULTS = []
DIARY_TEXT = """# diary
## FIRING #1 — 2026-12-19 — Facebook bare-caption decision
body
## FIRING #2 — 2026-12-19 — Zqxjkvbnm wobble failure
body
"""


def case(name, ok, detail=""):
    RESULTS.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name +
          ((" — " + detail) if detail and not ok else ""))


def run(env, *args):
    return subprocess.run([sys.executable, TARGET] + list(args),
                          capture_output=True, text=True, env=env)


def main():
    scratch = tempfile.mkdtemp(prefix="reg-test-")
    diary = os.path.join(scratch, "diary.md")
    with open(diary, "w", encoding="utf-8") as handle:
        handle.write(DIARY_TEXT)
    env = dict(os.environ)
    env["REGRESSION_CASES"] = os.path.join(scratch, "cases.json")
    proc = run(env, "build", "--diary", diary)
    case("build runs", proc.returncode == 0, proc.stdout + proc.stderr)
    payload = json.load(open(env["REGRESSION_CASES"], encoding="utf-8"))
    entries = payload["cases"]
    case("one case per firing", len(entries) == 2, str(len(entries)))
    case("citation kept", entries[0]["source"] ==
         "exit-handover.md FIRING #1", entries[0].get("source", ""))
    case("known class names its checker",
         entries[0]["check"] == "captioncheck.py", entries[0]["check"])
    case("unknown class reads NOT-RUN, never invented",
         entries[1]["check"] == "NOT-RUN", entries[1]["check"])
    proc = run(env, "run")
    case("runner reports coverage and exits on the gap",
         proc.returncode == 1 and "COVERAGE: 1/2" in proc.stdout,
         proc.stdout)
    failed = [name for name, ok in RESULTS if not ok]
    print(f"regression_test: {len(RESULTS) - len(failed)}/"
          f"{len(RESULTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
