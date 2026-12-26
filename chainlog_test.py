#!/usr/bin/env python3
"""CHAINLOG TESTS — prove the chain BITES: a tampered middle entry is
named by its sequence number, a deleted entry breaks the sequence,
and an honest chain verifies clean. Scratch files only.
Run: python3 chainlog_test.py — exit 0 only if every check passes.
"""
import json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chainlog

failures = []

def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)

def build_chain(directory):
    logfile = os.path.join(directory, "diary.jsonl")
    chainlog.append_entry(logfile, "first entry: gate opened")
    chainlog.append_entry(logfile, "second entry: video posted")
    chainlog.append_entry(logfile, "third entry: mistake logged")
    return logfile

def rewrite(logfile, records):
    with open(logfile, "w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record) + "\n")

def main():
    with tempfile.TemporaryDirectory() as directory:
        logfile = build_chain(directory)
        ok, message = chainlog.verify_chain(logfile)
        check("honest chain verifies", ok, message)

        records = chainlog.read_records(logfile)
        records[1]["entry"] = "second entry: quietly edited later"
        tampered = os.path.join(directory, "tampered.jsonl")
        rewrite(tampered, records)
        ok, message = chainlog.verify_chain(tampered)
        check("tampered middle entry is named",
              not ok and "entry 2" in message and "altered" in message,
              message)

        records = chainlog.read_records(logfile)
        del records[1]
        shortened = os.path.join(directory, "shortened.jsonl")
        rewrite(shortened, records)
        ok, message = chainlog.verify_chain(shortened)
        check("deleted entry breaks the sequence",
              not ok and "entry 2" in message, message)

        missing = os.path.join(directory, "never-written.jsonl")
        ok, message = chainlog.verify_chain(missing)
        check("missing log is NOT-RUN, not clean",
              not ok and message.startswith("NOT-RUN"), message)

    print(f"chainlog: {4 - len(failures)}/4 checks passed")
    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(main())
