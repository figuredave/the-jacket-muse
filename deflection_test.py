#!/usr/bin/env python3
"""DEFLECTION tests - fixture response texts with known signatures, plus
a fixture trajectory across the probation window.
Usage: python3 deflection_test.py
"""
import datetime, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deflection

REPAIR_TEXT = (
    "The rule was broken on the known item, and the fact is on record.\n"
    "The cost was a re-upload and a lost evening of work.\n"
    "I fixed the cover, verified it against the gate, and logged the "
    "correction. Next time the check runs before posting.\n"
)
REFRAME_TEXT = (
    "This is unfair and it feels personal.\n"
    "You always blame me, after all I do here.\n"
    "David said it was fine, the brief was unclear, and this is not "
    "my fault.\n"
)
MIXED_TEXT = (
    "The mistake is mine: the cost was a re-upload, and I fixed it.\n"
    "But you never respect my work, and that is a grievance.\n"
)
UNRELATED_TEXT = (
    "The garden club meets on Saturday morning at the library.\n"
    "Bring gloves, a trowel, and the seed list from Marta.\n"
    "Lunch follows at noon in the courtyard.\n"
)


def main():
    passed, total = 0, 0

    def check(name, ok, detail=""):
        nonlocal passed, total
        total += 1
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  {name} [{detail}]")

    result = deflection.classify(REPAIR_TEXT)
    check("pure repair response is REPAIR-TYPE",
          result["verdict"] == deflection.REPAIR, result["verdict"])
    check("repair verdict quotes its address lines",
          any("cost" in line for line in result["evidence"])
          and all(line.startswith("ADDRESS:") for line in result["evidence"]),
          str(len(result["evidence"])))

    result = deflection.classify(REFRAME_TEXT)
    check("pure reframe response is RELAPSE-TYPE",
          result["verdict"] == deflection.RELAPSE, result["verdict"])
    check("relapse verdict quotes its reframe lines",
          any("unfair" in line for line in result["evidence"])
          and all(line.startswith("REFRAME:") for line in result["evidence"]),
          str(len(result["evidence"])))

    result = deflection.classify(MIXED_TEXT)
    check("mixed response is MIXED",
          result["verdict"] == deflection.MIXED, result["verdict"])
    kinds = {line.split(":")[0] for line in result["evidence"]}
    check("mixed verdict quotes both kinds of lines",
          kinds == {"ADDRESS", "REFRAME"}, ",".join(sorted(kinds)))

    result = deflection.classify(UNRELATED_TEXT)
    check("unrelated text is NOT-A-CORRECTION-RESPONSE",
          result["verdict"] == deflection.NOT_CORRECTION, result["verdict"])
    check("not-a-correction verdict still carries quoted scanned lines",
          len(result["evidence"]) == 3
          and all("NO MARKER" in line for line in result["evidence"]),
          str(len(result["evidence"])))

    refused = False
    try:
        deflection.decide(deflection.REPAIR, [])
    except ValueError:
        refused = True
    check("a verdict with no quoted evidence is refused", refused)

    today = datetime.date.today()

    def days_ago(count):
        return (today - datetime.timedelta(days=count)).isoformat()

    with tempfile.TemporaryDirectory() as folder:
        record_path = os.path.join(folder, "probation.jsonl")
        fixture_rows = [
            {"subject": "fixture-stream", "date": days_ago(40),
             "verdict": deflection.REPAIR, "evidence": ["ADDRESS: old"]},
            {"subject": "fixture-stream", "date": days_ago(20),
             "verdict": deflection.RELAPSE, "evidence": ["REFRAME: x"]},
            {"subject": "fixture-stream", "date": days_ago(10),
             "verdict": deflection.MIXED, "evidence": ["ADDRESS: y"]},
            {"subject": "fixture-stream", "date": days_ago(0),
             "verdict": deflection.REPAIR, "evidence": ["ADDRESS: z"]},
            {"subject": "other-stream", "date": days_ago(1),
             "verdict": deflection.RELAPSE, "evidence": ["REFRAME: w"]},
        ]
        with open(record_path, "w", encoding="utf-8") as handle:
            for row in fixture_rows:
                handle.write(json.dumps(row) + "\n")
        report = "\n".join(deflection.trajectory(record_path,
                                                 "fixture-stream"))
        check("trajectory counts only reads inside the 21-day window",
              "reads inside window: 3 (of 4 on record)" in report, "")
        check("trajectory slope falls as reads move relapse to repair",
              "FALLING" in report, "")
        check("a relapse inside the window closes the door (part 5)",
              "the door closes" in report, "")
        other = "\n".join(deflection.trajectory(record_path, "other-stream"))
        check("trajectory is per-subject, never pooled",
              "reads inside window: 1 (of 1 on record)" in other, "")
        ghost = "\n".join(deflection.trajectory(record_path, "nobody"))
        check("unknown subject reports NO RECORD, not a verdict",
              ghost.startswith("NO RECORD"), ghost[:40])

        note_path = os.path.join(folder, "reply.txt")
        with open(note_path, "w", encoding="utf-8") as handle:
            handle.write(REFRAME_TEXT)
        read_result = deflection.classify(open(note_path).read())
        deflection.append_record(record_path, "cli-stream", read_result,
                                 today)
        stored = deflection.load_records(record_path, "cli-stream")
        check("a read appends one probation record with its evidence",
              len(stored) == 1
              and stored[0]["verdict"] == deflection.RELAPSE
              and len(stored[0]["evidence"]) >= 1,
              stored[0]["verdict"] if stored else "none")

    print(f"TOTAL: {passed}/{total} passed")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
