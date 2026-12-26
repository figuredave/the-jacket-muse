#!/usr/bin/env python3
"""Tests for nervous.py — a miniature nervous system in a temp dir:
a referenceless signal refused at the door, a routed signal delivered
to its day file with the full path traceable, an unrouted signal
flagged and never dropped, a dead nerve named by the reflex test, and
a tampered bus line caught by the chain. One bare-folder run proves
the plain-append fallback when chainlog is not beside the program.
Run: python3 nervous_test.py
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


def stage(with_chainlog):
    folder = tempfile.mkdtemp(prefix="nervous-mini-")
    shutil.copy(os.path.join(HERE, "nervous.py"), folder)
    if with_chainlog:
        shutil.copy(os.path.join(HERE, "chainlog.py"), folder)
    routes = {"routes": [
        {"id": "dog-barks", "source": "dog", "signal_class": "BARK",
         "addressees": ["day-file"],
         "destination": {"kind": "day_file"},
         "basis": "miniature basis, dog.py:1",
         "history_ref": None},
        {"id": "never-fired", "source": "ghost",
         "signal_class": "RULING", "addressees": ["nobody"],
         "destination": {"kind": "record_only"},
         "basis": "miniature basis, wired on paper only",
         "history_ref": None}]}
    with open(os.path.join(folder, "nervous.json"), "w",
              encoding="utf-8") as handle:
        json.dump(routes, handle)
    return folder


def run_cli(folder, arguments):
    env = dict(os.environ)
    env["NERVOUS_DAY_FILE"] = os.path.join(folder, "day.md")
    proc = subprocess.run(
        [sys.executable, os.path.join(folder, "nervous.py")]
        + arguments,
        capture_output=True, text=True, env=env, timeout=60)
    return proc.returncode, proc.stdout + proc.stderr


def day_text(folder):
    path = os.path.join(folder, "day.md")
    if not os.path.isfile(path):
        return ""
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def main():
    folder = stage(with_chainlog=True)

    code, out = run_cli(folder, ["fire", "BARK", "dog", "",
                                 "day-file"])
    check("referenceless signal refused",
          code == 1 and "REFUSED" in out, out)

    code, out = run_cli(folder, ["fire", "BARK", "dog",
                                 "miniature-log.md:7", "day-file"])
    check("referenced signal fires with an id",
          code == 0 and "FIRED NS-0001" in out, out)

    code, out = run_cli(folder, ["deliver"])
    check("routed signal delivered",
          code == 0 and "DELIVERED NS-0001" in out, out)
    check("delivery wrote the day file",
          "NS-0001" in day_text(folder)
          and "miniature-log.md:7" in day_text(folder))

    code, out = run_cli(folder, ["trace", "NS-0001"])
    check("trace shows fire -> route -> delivery",
          code == 0 and "FIRED NS-0001" in out
          and "dog-barks" in out and "DELIVERED" in out, out)

    code, out = run_cli(folder, ["fire", "COMPLETION", "stranger",
                                 "some-log.md:1", "day-file"])
    check("unmatched signal still fires onto the bus",
          code == 0 and "FIRED NS-0002" in out, out)
    code, out = run_cli(folder, ["deliver"])
    check("unrouted signal flagged, exit 1",
          code == 1 and "UNROUTED NS-0002" in out, out)
    code, out = run_cli(folder, ["trace", "NS-0002"])
    check("unrouted signal is on the record, not dropped",
          code == 0 and "UNROUTED" in out, out)
    code, out = run_cli(folder, ["deliver"])
    check("second deliver does not re-flag or re-deliver",
          "NS-0001" not in out and "NS-0002" not in out, out)

    code, out = run_cli(folder, ["reflexes"])
    check("reflexes names the live route and the dead nerve",
          code == 0 and "LIVE  dog-barks" in out
          and "DEAD  never-fired" in out, out)

    code, out = run_cli(folder, ["verify"])
    check("chain verifies clean", code == 0 and "CLEAN" in out, out)

    bus = os.path.join(folder, "nervous.jsonl")
    with open(bus, encoding="utf-8") as handle:
        lines = handle.readlines()
    record = json.loads(lines[0])
    record["entry"] = record["entry"].replace("dog", "cat", 1)
    lines[0] = json.dumps(record) + "\n"
    with open(bus, "w", encoding="utf-8") as handle:
        handle.writelines(lines)
    code, out = run_cli(folder, ["verify"])
    check("tampered bus line breaks the chain at a named link",
          code == 1 and "BROKEN" in out, out)

    bare = stage(with_chainlog=False)
    code, out = run_cli(bare, ["fire", "BARK", "dog",
                               "miniature-log.md:9", "day-file"])
    check("bare folder (no chainlog) still fires, plain append",
          code == 0 and "FIRED NS-0001" in out, out)
    code, out = run_cli(bare, ["verify"])
    check("bare folder verify answers NOT-RUN, never a fake clean",
          code == 2 and "NOT-RUN" in out, out)

    failed = [label for label, ok in RESULTS if not ok]
    print(f"nervous_test: {len(RESULTS) - len(failed)}/"
          f"{len(RESULTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
