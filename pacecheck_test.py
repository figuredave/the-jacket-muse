#!/usr/bin/env python3
"""Tests for pacecheck.py — a fixture gate.json in a temp file,
pointed to by GATE_FILE."""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "pacecheck.py")
RESULTS = []


def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))


def make_gate(videos):
    handle, path = tempfile.mkstemp(suffix=".json")
    with os.fdopen(handle, "w") as file:
        json.dump({"videos": videos, "venues": {}}, file)
    return path


def run(path, *args):
    env = dict(os.environ, GATE_FILE=path)
    proc = subprocess.run([sys.executable, TOOL, *args],
                          capture_output=True, text=True, env=env)
    return proc.returncode, proc.stdout


def video(name, posts):
    return {"name": name, "posted": [
        {"venue": venue, "date": day} for venue, day in posts]}


def main():
    stacked = make_gate({"v1": video("Same Figure", [
        ("facebook", "2026-12-20"), ("reddit", "2026-12-20")])})
    code, out = run(stacked, "scan")
    record("same-day stack flagged", code == 1 and
           "SAME-DAY STACK" in out)
    backtoback = make_gate({"v1": video("Same Figure", [
        ("facebook", "2026-12-20"), ("facebook", "2026-12-21")])})
    code, out = run(backtoback, "scan")
    record("back-to-back flagged", code == 1 and
           "BACK-TO-BACK" in out)
    blast = make_gate({
        "v1": video("Figure One", [("facebook", "2026-12-20")]),
        "v2": video("Figure Two", [("facebook", "2026-12-21")]),
        "v3": video("Figure Three", [("facebook", "2026-12-22")])})
    code, out = run(blast, "scan")
    record("venue blast flagged", code == 1 and
           "VENUE BLAST" in out)
    spaced = make_gate({
        "v1": video("Figure One", [("facebook", "2026-12-20")]),
        "v2": video("Figure Two", [("facebook", "2026-12-22")]),
        "v3": video("Figure One", [("reddit", "2026-12-24")])})
    code, out = run(spaced, "scan")
    record("spaced record is clean", code == 0 and "clean" in out,
           f"exit {code}: {out.strip()}")
    code, out = run(spaced, "figure", "Figure One")
    record("figure view lists its days", code == 0 and
           "2026-12-20" in out and "2026-12-24" in out)
    code, _ = run(spaced, "figure", "Nobody")
    record("unknown figure is NOT-RUN", code == 2)
    for path in (stacked, backtoback, blast, spaced):
        os.unlink(path)
    failed = [row for row in RESULTS if not row[1]]
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
