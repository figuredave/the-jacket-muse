#!/usr/bin/env python3
"""Tests for tranquility.py — fixture homes, canned citizen output.

Each fixture home carries the real margin.py (copied from beside
this test) and stub citizens whose entire job is printing the file
named in their scenario — tranquility's contract is reading those
citizens at their source, so the stubs stand exactly where the real
programs stand.
"""
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import tranquility  # noqa: E402

CHECKS = 0
FAILURES = []


def check(label, condition):
    global CHECKS
    CHECKS += 1
    if condition:
        print("PASS: " + label)
    else:
        FAILURES.append(label)
        print("FAIL: " + label)


STUB = ("import sys\n"
        "name = sys.argv[1] if len(sys.argv) > 1 else ''\n"
        "target = '{pattern}'\n"
        "if '{per_stream}' and len(sys.argv) > 2:\n"
        "    target = target.replace('*', sys.argv[2])\n"
        "try:\n"
        "    print(open(target).read())\n"
        "except OSError:\n"
        "    pass\n")


def stub(home, program, pattern, per_stream=False):
    body = STUB.format(pattern=pattern,
                       per_stream="yes" if per_stream else "")
    with open(os.path.join(home, program), "w") as handle:
        handle.write(body)


def write(home, filename, text):
    with open(os.path.join(home, filename), "w") as handle:
        handle.write(text)


def write_json(home, filename, data):
    write(home, filename, json.dumps(data))


def margin_entry(name, direction, limit, rule, value):
    return {"name": name, "direction": direction, "limit": limit,
            "rule": rule, "unit": "units", "source": "fixture:1",
            "practice": {"value": value, "basis": "fixture"}}


def fresh_home():
    return base_home()


def base_home():
    home = tempfile.mkdtemp(prefix="tranquility-fixture-")
    shutil.copy(os.path.join(HERE, "margin.py"),
                os.path.join(home, "margin.py"))
    write_json(home, "margin.json", {"limits": [
        margin_entry("crew_parallel", "max", 4, "minus_one", 3)]})
    stub(home, "titans.py", "titans-out.txt")
    write(home, "titans-out.txt", "The Gatekeeper — RISEN\n")
    stub(home, "beat.py", "beat-out.txt")
    write(home, "beat-out.txt",
          "BEAT BOOK — 5 on beat, 0 skipped beat(s), 0 unmeasurable, "
          "0 never landed\n")
    stub(home, "versions.py", "versions-out.txt")
    write(home, "versions-out.txt",
          "VERSION CHECK: 1 artifact(s), 1 record(s), 0 flag(s)\n")
    stub(home, "redeem.py", "redeem-out-*.txt", per_stream=True)
    stub(home, "virus.py", "virus-out.txt")
    write(home, "virus-out.txt", "SCAN: 0 infections\n")
    write_json(home, "redeem-cases.json", {"streams": {}})
    write_json(home, "medic-state.json", {"held": {}})
    write(home, "nervous.jsonl",
          json.dumps({"kind": "SIGNAL", "signal_id": "NS-1",
                      "signal_class": "ESCALATION"}) + "\n"
          + json.dumps({"kind": "DELIVERED", "signal_id": "NS-1"})
          + "\n")
    write(home, "dog-patrol-log.md", "patrol entry\n")
    write_json(home, "jacket-watch.json", {"repos": {}})
    write(home, "eye-log.jsonl", "look recorded\n")
    return home


def test_tranquil():
    home = base_home()
    result = tranquility.compute_state(home)
    check("all quiet + watchers alive → TRANQUIL",
          result["verdict"] == "TRANQUIL")
    check("no blind spots in the quiet home", result["blind"] == [])


def test_weight_from_progressing_redemption():
    home = fresh_home()
    write_json(home, "redeem-cases.json", {"streams": {
        "posting": {"status": "in redemption"}}})
    write(home, "redeem-out-posting.txt",
          "EVIDENCE: posting — status: in redemption\n"
          "  [UNMET] verified-clean streak 0/10\n"
          "  [MET] make-good [verification]: done\n"
          "TERMS MET: 1/3\n")
    result = tranquility.compute_state(home)
    check("open progressing redemption → WEIGHT, not DISTURBED",
          result["verdict"] == "WEIGHT")
    check("the weight names the case",
          any("posting" in line for item in result["weights"]
              for line in item["lines"]))


def test_breach_disturbs():
    home = base_home()
    write_json(home, "margin.json", {"limits": [
        margin_entry("repost_gap", "min", 3, "plus_one", 0)]})
    result = tranquility.compute_state(home)
    check("a margin breach → DISTURBED", result["verdict"] == "DISTURBED")
    check("the breach is named",
          any("BREACH" in line for item in result["alarms"]
              for line in item["lines"]))


def test_stale_watcher_blinds_first():
    home = fresh_home()
    write_json(home, "margin.json", {"limits": [
        margin_entry("repost_gap", "min", 3, "plus_one", 0)]})
    old = time.time() - 2 * 24 * 3600
    dog_log = os.path.join(home, "dog-patrol-log.md")
    os.utime(dog_log, (old, old))
    result = tranquility.compute_state(home)
    check("stale watcher + breach → BLIND outranks DISTURBED",
          result["verdict"] == "BLIND")
    check("the blind list names the Dog",
          any("Dog" in name for name in result["blind"]))


def test_missing_surface_file_blinds():
    home = base_home()
    os.remove(os.path.join(home, "medic-state.json"))
    result = tranquility.compute_state(home)
    check("a missing surface file → BLIND", result["verdict"] == "BLIND")
    check("the dark surface is named",
          any(item["name"] == "medic" and item["state"] == "blind"
              for item in result["surfaces"]))


def test_stalled_redemption_alarms():
    home = fresh_home()
    write_json(home, "redeem-cases.json", {"streams": {
        "eagle-patrol": {"status": "in redemption"}}})
    write(home, "redeem-out-eagle-patrol.txt",
          "EVIDENCE: eagle-patrol — status: in redemption\n"
          "  [UNMET] verified-clean streak 0/5\n"
          "  [UNMET] make-good [reliability]: NOT EVIDENCED\n"
          "TERMS MET: 0/2\n")
    result = tranquility.compute_state(home)
    check("a redemption case not progressing → DISTURBED",
          result["verdict"] == "DISTURBED")
    check("the stalled case is named NOT PROGRESSING",
          any("NOT PROGRESSING" in line for item in result["alarms"]
              for line in item["lines"]))


def main():
    test_tranquil()
    test_weight_from_progressing_redemption()
    test_breach_disturbs()
    test_stale_watcher_blinds_first()
    test_missing_surface_file_blinds()
    test_stalled_redemption_alarms()
    print(f"tranquility_test: {CHECKS - len(FAILURES)}/{CHECKS} checks")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
