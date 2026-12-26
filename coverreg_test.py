#!/usr/bin/env python3
"""Tests for coverreg.py — a fixture registry in a temp file,
pointed to by COVERREG_FILE."""
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "coverreg.py")
RESULTS = []


def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))


def run(path, *args):
    env = dict(os.environ, COVERREG_FILE=path)
    proc = subprocess.run([sys.executable, TOOL, *args],
                          capture_output=True, text=True, env=env)
    return proc.returncode, proc.stdout


def main():
    path = os.path.join(tempfile.mkdtemp(), "covers.json")
    code, _ = run(path, "check", "vidA", "cyan/pink")
    record("fresh video + pairing passes", code == 0,
           f"exit {code}")
    code, _ = run(path, "add", "vidA", "abc123", "cyan/pink",
                  "a.png", "2026-12-25")
    record("recording a cover works", code == 0)
    code, out = run(path, "check", "vidA", "blue/green")
    record("second cover for one video fails", code == 1 and
           "one cover" in out)
    code, out = run(path, "check", "vidB", "pink/cyan")
    record("same pairing reversed fails", code == 1 and
           "already used" in out)
    code, out = run(path, "add", "vidB", "def456", "Cyan / Pink",
                    "b.png", "2026-12-25")
    record("reused pairing refused at add", code == 1 and
           "REFUSED" in out)
    code, _ = run(path, "add", "vidB", "def456", "blue/green",
                  "b.png", "2026-12-25")
    record("fresh pairing records", code == 0)
    code, out = run(path, "list")
    record("list shows both covers", code == 0 and
           "2 finished covers" in out)
    failed = [row for row in RESULTS if not row[1]]
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
