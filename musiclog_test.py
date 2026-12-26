#!/usr/bin/env python3
"""Tests for musiclog.py — a fixture registry in a temp file,
pointed to by MUSICLOG_FILE."""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "musiclog.py")
RESULTS = []


def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))


def make_registry(entries):
    handle, path = tempfile.mkstemp(suffix=".json")
    with os.fdopen(handle, "w") as file:
        json.dump({"law": "fixture", "entries": entries}, file)
    return path


def run(path, *args):
    env = dict(os.environ, MUSICLOG_FILE=path)
    proc = subprocess.run([sys.executable, TOOL, *args],
                          capture_output=True, text=True, env=env)
    return proc.returncode, proc.stdout


ENTRY = {"date": "2026-12-24", "video_id": "vid1",
         "track": "Dark Anthem", "artist": "Shelf Artist",
         "fit": "scary figure, scary song"}


def main():
    path = make_registry([ENTRY])
    code, _ = run(path, "check", "Fresh Tune")
    record("fresh track passes", code == 0, f"exit {code}")
    code, out = run(path, "check", "dark anthem!")
    record("same track (normalized) fails", code == 1 and
           "twice in a row" in out)
    code, out = run(path, "log", "2026-12-25", "vid2", "Dark Anthem",
                    "Shelf Artist", "again")
    record("logging a repeat is refused", code == 1 and
           "REFUSED" in out)
    code, _ = run(path, "log", "2026-12-25", "vid2", "Fresh Tune",
                  "Shelf Artist", "fits the new figure")
    record("logging a fresh track works", code == 0)
    code, out = run(path, "last")
    record("last shows the fresh entry", code == 0 and
           "Fresh Tune" in out)
    code, out = run(path, "check", "Fresh Tune")
    record("rotation moved: fresh is now the last", code == 1)
    code, out = run(path, "log", "2026-12-25", "vid3", "Fresh Tune",
                    "Shelf Artist", "again", "YouTube Shorts shelf")
    record("repeat-in-a-row refused even with a shelf field",
           code == 1 and "REFUSED" in out)
    code, _ = run(path, "log", "2026-12-25", "vid3", "Shelf Tune",
                  "Shelf Artist", "fits", "YouTube Shorts shelf")
    record("logging with a shelf works", code == 0)
    code, out = run(path, "last")
    record("last entry carries the recorded shelf",
           code == 0 and "YouTube Shorts shelf" in out)
    bare = make_registry([])
    code, _ = run(bare, "log", "2026-12-25", "vid9", "Bare Tune",
                  "Shelf Artist", "fits")
    record("logging without a shelf still works", code == 0)
    code, out = run(bare, "last")
    record("shelfless entry is stamped UNRECORDED, never guessed",
           code == 0 and "UNRECORDED" in out)
    os.unlink(bare)
    empty = make_registry([])
    code, _ = run(empty, "check", "Anything")
    record("empty log passes any track", code == 0)
    code, out = run(empty, "last")
    record("empty log says EMPTY", "EMPTY" in out)
    missing = os.path.join(tempfile.mkdtemp(), "nope.json")
    code, out = run(missing, "check", "X")
    record("missing registry is NOT-RUN", code == 2 and
           "NOT-RUN" in out)
    for path in (path, empty):
        os.unlink(path)
    failed = [row for row in RESULTS if not row[1]]
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
