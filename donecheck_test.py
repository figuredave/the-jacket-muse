#!/usr/bin/env python3
"""Tests for donecheck.py — a fixture gate.json in a temp file,
pointed to by GATE_FILE."""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "donecheck.py")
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


def video(title, cover):
    return {"name": "Fixture", "desc_check": "clean",
            "studio_ai": "No", "quotes_title": title,
            "quotes_cover": cover, "posted": []}


def main():
    mixed = make_gate({
        "doneVid": video("yes", "yes"),
        "halfVid": video("yes", "no"),
        "bareVid": video(None, None)})
    code, out = run(mixed, "scan")
    record("scan flags the HALF video", code == 1 and
           "halfVid" in out and "HALF 1" in out)
    record("scan counts DONE 1", "DONE 1" in out)
    code, _ = run(mixed, "check", "doneVid")
    record("done video checks 0", code == 0)
    code, out = run(mixed, "check", "halfVid")
    record("half video checks 1 HALF", code == 1 and "HALF" in out)
    code, out = run(mixed, "check", "bareVid")
    record("bare video is UNTOUCHED", code == 1 and
           "UNTOUCHED" in out)
    code, _ = run(mixed, "check", "ghostVid")
    record("unknown id is NOT-RUN", code == 2)
    clean = make_gate({"onlyDone": video("yes", "yes")})
    code, out = run(clean, "scan")
    record("clean gate scans 0", code == 0 and "HALF 0" in out)
    for path in (mixed, clean):
        os.unlink(path)
    failed = [row for row in RESULTS if not row[1]]
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
