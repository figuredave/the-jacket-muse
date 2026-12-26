#!/usr/bin/env python3
"""Tests for THE ADD GATE — no real job = don't add, at the door
(patterns.md:89). Fixtures prove both sides: a job whose words leave
a footprint in the standing records PASSES with the hits cited; a
job with no footprint and no David order is refused NO-REAL-JOB; a
David-order citation passes on its own, because his direct order IS
a real job. Runs against scratch fixture records only.
Run: python3 addgate_test.py — prints N/N passed, exit 0 if all pass.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = []


def check(label, condition, detail=""):
    RESULTS.append((label, bool(condition)))
    print(("PASS " if condition else "FAIL ") + label
          + ((" — " + detail) if detail and not condition else ""))


def run_gate(folder, *arguments):
    env = dict(os.environ)
    env["ADDGATE_SOURCES"] = os.pathsep.join(
        os.path.join(folder, name)
        for name in ("state.json", "beat.json", "gate.json",
                     "rebuild-queue.json"))
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "addgate.py")]
        + list(arguments), capture_output=True, text=True, timeout=60,
        env=env)
    return proc.returncode, proc.stdout + proc.stderr


def write_fixtures(folder):
    state = {"workers": [], "rebuild_queue": [["abc123", "owl cover"]]}
    beat = {"beats": [{"name": "dog (watchdog patrol)",
                       "cadence_hours": 6}]}
    gate = {"venues": {"reddit": {"rules_read": "2026-12-22"}},
            "videos": {}}
    queue = [{"video": "abc123", "reason": "thumbnail rebuild owed"}]
    payloads = {"state.json": state, "beat.json": beat,
                "gate.json": gate, "rebuild-queue.json": queue}
    for name, payload in payloads.items():
        with open(os.path.join(folder, name), "w",
                  encoding="utf-8") as handle:
            json.dump(payload, handle)


def main():
    with tempfile.TemporaryDirectory() as folder:
        write_fixtures(folder)
        code, out = run_gate(folder, "check", "The Lantern",
                             "--job", "patrol the watchdog log and "
                                      "bark at skipped beats")
        check("a job with a footprint in the records PASSES",
              code == 0 and "VERDICT: PASS" in out
              and "watchdog" in out, out[-300:])
        code, out = run_gate(folder, "check", "The Moon Juggler",
                             "--job", "juggle invisible moonbeams "
                                      "for luck at midnight")
        check("a job with no footprint is refused NO-REAL-JOB",
              code == 1 and "VERDICT: NO-REAL-JOB" in out, out[-300:])
        code, out = run_gate(folder, "check", "The Moon Juggler",
                             "--job", "juggle invisible moonbeams "
                                      "for luck at midnight",
                             "--order", "David, 2026-12-26: build "
                                        "the moon juggler")
        check("a David-order citation passes the gate on its own",
              code == 0 and "VERDICT: PASS" in out
              and "direct order IS a real job" in out, out[-300:])
        code, out = run_gate(folder, "check", "The Venue Clerk",
                             "--job", "check reddit venue rules "
                                      "before posting")
        check("gate venues count as footprint ground",
              code == 0 and "'reddit'" in out, out[-300:])
    failed = [label for label, passed in RESULTS if not passed]
    print(str(len(RESULTS) - len(failed)) + "/" + str(len(RESULTS))
          + " passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
