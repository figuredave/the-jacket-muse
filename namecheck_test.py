#!/usr/bin/env python3
"""Tests for namecheck.py — a miniature kit folder in temp space:
a bridged root README, an unbridged project README, a bridged
project README."""
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "namecheck.py")
RESULTS = []

BRIDGED = ("# The Door Name\n"
           "*Technical name: the field term.*\n\nBody text.\n")
UNBRIDGED = "# The Other Project\n\nNo bridge line here.\n"


def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))


def write(path, text):
    with open(path, "w") as handle:
        handle.write(text)


def run(root):
    proc = subprocess.run([sys.executable, TOOL, "check", root],
                          capture_output=True, text=True)
    return proc.returncode, proc.stdout


def main():
    root = tempfile.mkdtemp(prefix="namecheck-")
    write(os.path.join(root, "README.md"), BRIDGED)
    os.mkdir(os.path.join(root, "proj-a"))
    write(os.path.join(root, "proj-a", "README.md"), UNBRIDGED)
    os.mkdir(os.path.join(root, "proj-b"))
    write(os.path.join(root, "proj-b", "README.md"), BRIDGED)
    code, out = run(root)
    record("unbridged README fails the run", code == 1,
           f"exit {code}")
    record("the failure is named", "proj-a" in out)
    record("bridged ones pass", out.count("PASS") == 2)
    record("tally reads 2/3", "2/3 READMEs" in out)
    write(os.path.join(root, "proj-a", "README.md"), BRIDGED)
    code, out = run(root)
    record("all bridged passes", code == 0 and
           "3/3 READMEs" in out)
    empty = tempfile.mkdtemp(prefix="namecheck-empty-")
    code, out = run(empty)
    record("no READMEs is NOT-RUN", code == 2 and "NOT-RUN" in out)
    failed = [row for row in RESULTS if not row[1]]
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
