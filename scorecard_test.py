#!/usr/bin/env python3
"""Tests for scorecard.py — the measurement stack.
Fixtures prove: (1) the frozen FEB-50 battery refuses a tampered
copy and accepts a properly recorded version bump; (2) the pass^3
boundary sits at exactly 3 consecutive clean runs; (3) the monthly
scorecard is exactly 6 numbers, each with its source, NOT-RUN
named when a source is unreadable.
Run: python3 scorecard_test.py
"""
import copy, json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scorecard

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = []


def check(label, condition):
    RESULTS.append((label, bool(condition)))
    print(("PASS " if condition else "FAIL ") + label)


def write_json(folder, name, data):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle)
    return path


def fixture_ledger(folder):
    ledger = {"streams": {
        "edge-three": {"streak": 3, "last_failure": None},
        "only-two": {"streak": 2, "last_failure": None},
        "fallen": {"streak": 0,
                   "last_failure": {"kind": "failure",
                                    "date": "2026-12-25"}},
        "fresh": {"streak": 0, "last_failure": None},
    }}
    return write_json(folder, "trustledger.json", ledger)


def fixture_sandbox(folder):
    gate = {"videos": {
        "vid-a": {"desc_check": "clean", "studio_ai": "No"},
        "vid-b": {"desc_check": "clean", "studio_ai": "Yes"},
        "vid-c": {"desc_check": None, "studio_ai": "No"}},
        "venues": {"reddit": {"rules_read": "2026-12-22"},
                   "youtube": {"rules_read": "2026-12-22"},
                   "nowhere": {}}}
    write_json(folder, "gate.json", gate)
    write_json(folder, "titans.json", [{"name": "One"},
                                       {"name": "Two"}])
    codify = {"entries": [{"status": "coded"}, {"status": "coded"},
                          {"status": "words"}, {"status": "partial"}]}
    write_json(folder, "codify.json", codify)
    fixture_ledger(folder)


def test_battery_frozen():
    folder = tempfile.mkdtemp()
    real_path = os.path.join(HERE, "feb50.json")
    battery, loaded = scorecard.load_json(real_path)
    check("real battery loads", loaded)
    check("real battery validates frozen", loaded and
          scorecard.validate_battery(battery) is None)
    status, _lines, counts = scorecard.run_battery(real_path, HERE)
    check("real battery scores 50 items", status == "SCORED" and
          sum(counts.values()) == 50)
    tampered = copy.deepcopy(battery)
    tampered["items"][0]["expected"] = 999
    path = write_json(folder, "feb50.json", tampered)
    status, lines, _counts = scorecard.run_battery(path, HERE)
    check("tampered battery refused", status == "REFUSED" and
          "TAMPERED" in lines[0])
    bumped = copy.deepcopy(tampered)
    bumped["amendments"] = [{"version": battery["version"],
                             "sha256": battery["sha256"]}]
    bumped["version"] = "1.1"
    bumped["sha256"] = scorecard.battery_hash(bumped["items"])
    path = write_json(folder, "feb50.json", bumped)
    status, _lines, _counts = scorecard.run_battery(path, HERE)
    check("recorded version bump accepted", status == "SCORED")


def test_passk_boundary():
    folder = tempfile.mkdtemp()
    ledger_path = fixture_ledger(folder)
    data, loaded = scorecard.load_json(ledger_path)
    rows = dict((name, verdict) for name, _streak, verdict
                in scorecard.trust_verdicts(data, 3))
    check("streak exactly 3 is RELIABLE",
          loaded and rows["edge-three"] == "RELIABLE")
    check("streak 2 is NOT-YET", rows["only-two"] == "NOT-YET")
    check("streak 0 with failure is IN-REDEMPTION",
          rows["fallen"] == "IN-REDEMPTION")
    check("streak 0 without failure is NOT-YET",
          rows["fresh"] == "NOT-YET")
    rows = dict((name, verdict) for name, _streak, verdict
                in scorecard.trust_verdicts(data, 2))
    check("--k generalises: streak 2 RELIABLE at k=2",
          rows["only-two"] == "RELIABLE")


def test_monthly_six():
    folder = tempfile.mkdtemp()
    fixture_sandbox(folder)
    battery_path = os.path.join(HERE, "feb50.json")
    numbers = scorecard.monthly_numbers(folder, battery_path, 3)
    check("scorecard has exactly 6 numbers", len(numbers) == 6)
    check("every number names its source",
          all(source for _name, _value, source in numbers))
    values = dict((name, value) for name, value, _src in numbers)
    check("verified_real counts clean+No only",
          values["verified_real videos"] == 1)
    check("venues with rules counted",
          values["venues with rules on record"] == 2)
    check("codify coverage is 50.0%",
          values["codify coverage %"] == 50.0)
    check("RELIABLE streams counted at k=3",
          values["trust streams RELIABLE"] == 1)
    os.remove(os.path.join(folder, "titans.json"))
    numbers = scorecard.monthly_numbers(folder, battery_path, 3)
    values = dict((name, value) for name, value, _src in numbers)
    check("unreadable source is NOT-RUN, never a number",
          values["titans standing"] == "NOT-RUN")


def main():
    test_battery_frozen()
    test_passk_boundary()
    test_monthly_six()
    failed = [label for label, ok in RESULTS if not ok]
    print(f"scorecard_test: {len(RESULTS) - len(failed)}/"
          f"{len(RESULTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
