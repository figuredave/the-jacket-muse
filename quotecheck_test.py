#!/usr/bin/env python3
"""Tests for quotecheck.py — a fixture bank in a temp file,
pointed to by QUOTECHECK_FILE."""
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "quotecheck.py")
RESULTS = []
QUOTE = "The ego is loudest right before it falls."


def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))


def run(path, *args):
    env = dict(os.environ, QUOTECHECK_FILE=path)
    proc = subprocess.run([sys.executable, TOOL, *args],
                          capture_output=True, text=True, env=env)
    return proc.returncode, proc.stdout


def main():
    path = os.path.join(tempfile.mkdtemp(), "quotes.json")
    code, _ = run(path, "check", QUOTE)
    record("unbanked quote passes", code == 0, f"exit {code}")
    code, _ = run(path, "bank", "2026-12-25", "facebook", QUOTE)
    record("banking works", code == 0)
    code, out = run(path, "check", QUOTE)
    record("banked quote fails check", code == 1 and
           "already banked" in out)
    code, out = run(path, "check", "the ego is loudest, right "
                                   "before it falls!")
    record("re-punctuated repeat still caught", code == 1)
    code, out = run(path, "bank", "2026-12-26", "threads", QUOTE)
    record("double banking refused", code == 1 and
           "REFUSED" in out)
    code, _ = run(path, "check", "A completely different sentence.")
    record("different quote passes", code == 0)
    code, out = run(path, "count")
    record("count reads 1", code == 0 and out.startswith("1 "))
    quote_file = os.path.join(tempfile.mkdtemp(), "q.txt")
    with open(quote_file, "w") as handle:
        handle.write(QUOTE)
    code, _ = run(path, "check", "--file", quote_file)
    record("file quote checked against bank", code == 1)
    failed = [row for row in RESULTS if not row[1]]
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
