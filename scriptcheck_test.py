#!/usr/bin/env python3
"""Tests for scriptcheck.py — fixture scripts in temp files."""
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "scriptcheck.py")
RESULTS = []


def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))


def write_temp(text):
    handle, path = tempfile.mkstemp(suffix=".txt")
    with os.fdopen(handle, "w") as file:
        file.write(text)
    return path


def run(*paths):
    proc = subprocess.run([sys.executable, TOOL, "check", *paths],
                          capture_output=True, text=True)
    return proc.returncode, proc.stdout


CLEAN = ("The figure steps into the light and turns slowly.\n"
         "A different rhythm carries the second scene forward.\n"
         "Nothing here resembles the earlier wording at all.\n")

REPEAT_WITHIN = (
    "The figure steps into the light and turns slowly toward us.\n"
    "Something else entirely happens in the middle passage.\n"
    "The figure steps into the light and turns slowly toward us.\n")


def main():
    clean = write_temp(CLEAN)
    code, _ = run(clean)
    record("clean script passes", code == 0, f"exit {code}")
    within = write_temp(REPEAT_WITHIN)
    code, out = run(within)
    record("repeated sentence flagged", code == 1 and
           "REPEATED SENTENCE" in out)
    shingle_a = write_temp(
        "Now we move to the part where the hero lifts the gate "
        "slowly.\n")
    shingle_b = write_temp(
        "Later we move to the part where the hero lifts the gate "
        "slowly again.\n")
    code, out = run(shingle_a, shingle_b)
    record("shared phrasing across files flagged", code == 1 and
           "REPEATED PHRASING" in out)
    short = write_temp("Cut to black.\nFade in.\nCut to black.\n")
    code, _ = run(short)
    record("short stage directions ignored", code == 0)
    for path in (clean, within, shingle_a, shingle_b, short):
        os.unlink(path)
    failed = [row for row in RESULTS if not row[1]]
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
