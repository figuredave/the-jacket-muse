#!/usr/bin/env python3
"""Tests for titans.py — the muster judged on a miniature roll:
a titan with all five marks rises; one missing mark downs it with
the mark named; an unbuilt candidate is refused from the roll; a
titan down on TESTED takes the word "operational" off the verdict
line. Fixtures only — the real roll is never touched here.
"""
import json
import os
import shutil
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import titans

failures = []


def check(label, condition, detail=""):
    if condition:
        print(f"PASS: {label}")
    else:
        print(f"FAIL: {label} — {detail}")
        failures.append(label)


GOOD_PROGRAM = '''#!/usr/bin/env python3
"""A miniature giant."""


def greet(name):
    return "hello " + name


if __name__ == "__main__":
    print(greet("world"))
'''

GOOD_SUITE = '''#!/usr/bin/env python3
import sys
print("miniature suite: 1/1 passed")
sys.exit(0)
'''

BAD_SUITE = '''#!/usr/bin/env python3
import sys
print("miniature suite: 0/1 passed")
sys.exit(1)
'''


def write_file(folder, name, text):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def ledger_record(venue):
    return {"artifact": "giant.py", "version": "v1", "venue": venue,
            "date": "2026-12-25", "status": "live",
            "evidence": "fixture record"}


def build_homes(root, suite_text=GOOD_SUITE, ledger_records=None,
                zip_names=("giant.py",)):
    sandbox = os.path.join(root, "sandbox")
    kit = os.path.join(root, "kit")
    os.makedirs(sandbox)
    os.makedirs(kit)
    write_file(sandbox, "giant.py", GOOD_PROGRAM)
    write_file(sandbox, "giant_test.py", suite_text)
    shutil.copy(os.path.join(HERE, "readability.py"),
                os.path.join(sandbox, "readability.py"))
    if ledger_records is None:
        ledger_records = [ledger_record("sandbox"), ledger_record("kit")]
    write_file(sandbox, "versions.json", json.dumps(ledger_records))
    with zipfile.ZipFile(os.path.join(kit, "the-jacket.zip"), "w") as arc:
        for name in zip_names:
            arc.writestr(name, GOOD_PROGRAM)
    roll_path = write_file(root, "roll.json", json.dumps([
        {"name": "The Miniature Giant", "program": "giant.py",
         "kit_name": "giant.py", "evidence": "fixture"},
    ]))
    return {"here": root, "sandbox": sandbox, "kit": kit,
            "roll": roll_path}


def judge_single(homes):
    entries = titans.load_roll(homes)
    accepted, refused = titans.validate_roll(entries, homes)
    records = titans.load_ledger(homes)
    judged = [titans.judge_titan(entry, homes, records)
              for entry in accepted]
    return judged, refused


def test_all_marks_rise():
    with tempfile.TemporaryDirectory() as root:
        homes = build_homes(root)
        judged, refused = judge_single(homes)
        check("complete titan rises 5/5",
              len(judged) == 1 and judged[0]["risen"]
              and judged[0]["marks_held"] == 5,
              str(judged))
        check("no refusals on a built roll", refused == [], str(refused))
        line, standing = titans.verdict_line(judged)
        check("verdict names the body operational",
              "operational" in line and standing == 1, line)


def test_missing_mark_named():
    records = [ledger_record("sandbox")]
    with tempfile.TemporaryDirectory() as root:
        homes = build_homes(root, ledger_records=records)
        judged, _ = judge_single(homes)
        missing = [gap["mark"] for gap in judged[0]["missing"]]
        check("one missing mark downs the titan",
              not judged[0]["risen"] and judged[0]["marks_held"] == 4,
              str(judged[0]))
        check("the missing mark is LEDGERED, named",
              missing == ["LEDGERED"], str(missing))
        check("the reason names the kit venue",
              "kit" in judged[0]["missing"][0]["reason"],
              judged[0]["missing"][0]["reason"])


def test_unbuilt_candidate_refused():
    with tempfile.TemporaryDirectory() as root:
        homes = build_homes(root)
        entries = titans.load_roll(homes)
        entries.append({"name": "The Ghost", "program": "ghost.py",
                        "kit_name": "ghost.py", "evidence": "none"})
        accepted, refused = titans.validate_roll(entries, homes)
        check("unbuilt candidate refused from the roll",
              len(accepted) == 1 and len(refused) == 1
              and refused[0]["name"] == "The Ghost",
              str(refused))
        check("refusal carries its reason",
              "no build on record" in refused[0]["reason"],
              refused[0]["reason"])


def test_tested_down_blocks_operational():
    with tempfile.TemporaryDirectory() as root:
        homes = build_homes(root, suite_text=BAD_SUITE)
        judged, _ = judge_single(homes)
        missing = [gap["mark"] for gap in judged[0]["missing"]]
        check("failing suite downs the titan on TESTED",
              missing == ["TESTED"], str(missing))
        line, standing = titans.verdict_line(judged)
        check("verdict line refuses the word operational",
              "NOT OPERATIONAL" in line and standing == 0, line)


def test_unsealed_named():
    with tempfile.TemporaryDirectory() as root:
        homes = build_homes(root, zip_names=("other.py",))
        judged, _ = judge_single(homes)
        missing = [gap["mark"] for gap in judged[0]["missing"]]
        check("absent from the zip downs the titan on SEALED",
              missing == ["SEALED"], str(missing))


def main():
    test_all_marks_rise()
    test_missing_mark_named()
    test_unbuilt_candidate_refused()
    test_tested_down_blocks_operational()
    test_unsealed_named()
    if failures:
        print(f"\n{len(failures)} FAILING: {failures}")
        return 1
    print("\nALL TITANS TESTS PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
