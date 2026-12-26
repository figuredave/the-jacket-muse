#!/usr/bin/env python3
"""Tests for THE REFERENCE POINT — the general distance-from-reference
instrument (patterns.md:35). A reading is MEASURED only when the
reference's own declared citizen supplies the value; every other road
(no citizen, wrong citizen, no value, unknown reference) lands on
NOT-RUN, recorded, never estimated. Runs against a scratch registry;
the real registry is never touched.
Run: python3 reference_test.py — prints N/N passed, exit 0 if all pass.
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


def run_tool(folder, *arguments):
    env = dict(os.environ)
    env["REFERENCE_FILE"] = os.path.join(folder, "reference.json")
    proc = subprocess.run(
        [sys.executable, os.path.join(folder, "reference.py")]
        + list(arguments), capture_output=True, text=True, timeout=60,
        env=env)
    return proc.returncode, proc.stdout + proc.stderr


def last_reading(folder):
    with open(os.path.join(folder, "reference.json"),
              encoding="utf-8") as handle:
        return json.load(handle)["readings"][-1]


def main():
    with tempfile.TemporaryDirectory() as folder:
        for name in ("reference.py", "reference.json"):
            shutil.copy2(os.path.join(HERE, name),
                         os.path.join(folder, name))
        code, out = run_tool(folder, "list")
        check("the seeded registry lists the masters on record",
              code == 0 and "kong-donkey-kong-master" in out
              and "stanley-quarter-park-master" in out, out[-200:])
        check("the Spine and the frozen medic baseline are seeded",
              "the-spine" in out and "medic-gate-config-baseline" in out,
              out[-200:])
        code, out = run_tool(folder, "measure", "cover-abc",
                             "--against", "kong-donkey-kong-master",
                             "--value", "0.42", "--by", "owl.py")
        last = last_reading(folder)
        check("a reading from the declared citizen is MEASURED",
              code == 0 and last["status"] == "MEASURED"
              and last["distance"] == 0.42, out[-200:])
        code, out = run_tool(folder, "measure", "cover-abc",
                             "--against", "kong-donkey-kong-master",
                             "--value", "0.10", "--by", "gate.py")
        last = last_reading(folder)
        check("a value from the wrong citizen is NOT-RUN, recorded",
              code == 1 and last["status"] == "NOT-RUN"
              and "distance" not in last, out[-200:])
        code, out = run_tool(folder, "measure", "cover-abc",
                             "--against", "kong-donkey-kong-master")
        check("no value supplied is NOT-RUN, never estimated",
              code == 1
              and last_reading(folder)["status"] == "NOT-RUN",
              out[-200:])
        code, out = run_tool(folder, "measure", "some-platform",
                             "--against", "youtube-master-model",
                             "--value", "3", "--by", "sync.py")
        status = last_reading(folder)["status"]
        check("a reference with no citizen can never be MEASURED",
              code == 1 and status == "NOT-RUN", out[-200:])
        code, out = run_tool(folder, "measure", "thing",
                             "--against", "no-such-reference")
        check("an unknown reference is refused by name",
              code == 2 and "no reference point named" in out,
              out[-200:])
    failed = [label for label, passed in RESULTS if not passed]
    print(str(len(RESULTS) - len(failed)) + "/" + str(len(RESULTS))
          + " passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
