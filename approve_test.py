#!/usr/bin/env python3
"""APPROVE TESTS — prove the approver BITES: pending lists only the
undecided, accept marks APPROVED-FOR-APPLY and prints the exact edit
without touching any memory file, reject without --why is refused,
reject with a reason records it, a decided id cannot be decided
twice, an unknown id errors, and the decisions chain verifies.
Run: python3 approve_test.py — exit 0 only if every check passes.
"""
import hashlib, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import approve

failures = []

def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)

PROPOSALS = [
    {"id": "P-aaaa000001", "kind": "ADD", "target": "MEMORY.md",
     "text": "First staged proposal text.", "evidence": "day.md:L3",
     "importance": 5, "reason": "level high = 4, kind correction +1",
     "status": "PENDING"},
    {"id": "P-bbbb000002", "kind": "SUPERSEDE", "target": "MEMORY.md",
     "text": "Second staged proposal text.", "evidence": "day.md:L9",
     "importance": 4, "reason": "level high = 4", "status": "PENDING"},
]


def main():
    with tempfile.TemporaryDirectory() as directory:
        proposals_path = os.path.join(directory, "proposals.jsonl")
        decisions_path = os.path.join(directory, "decisions.jsonl")
        memory_path = os.path.join(directory, "MEMORY.md")
        with open(proposals_path, "w", encoding="utf-8") as handle:
            for proposal in PROPOSALS:
                handle.write(json.dumps(proposal) + "\n")
        with open(memory_path, "w", encoding="utf-8") as handle:
            handle.write("# MEMORY.md fixture\n")
        with open(memory_path, "rb") as handle:
            before = hashlib.sha256(handle.read()).hexdigest()

        pending = approve.list_pending(proposals_path, decisions_path)
        check("both proposals start pending", len(pending) == 2,
              f"pending={len(pending)}")

        word, message = approve.decide(proposals_path, decisions_path,
                                       "P-bbbb000002", "REJECTED", "")
        check("reject without --why is refused", word == "REFUSED",
              message)

        word, message = approve.decide(proposals_path, decisions_path,
                                       "P-aaaa000001", "ACCEPTED", "")
        check("accept marks APPROVED-FOR-APPLY", word == "ACCEPTED",
              message.splitlines()[0])
        check("accept prints the exact edit text",
              "First staged proposal text." in message, "edit in message")

        word, message = approve.decide(proposals_path, decisions_path,
                                       "P-bbbb000002", "REJECTED",
                                       "evidence too thin")
        check("reject with a reason records",
              word == "REJECTED" and "evidence too thin" in message,
              message)

        word, message = approve.decide(proposals_path, decisions_path,
                                       "P-aaaa000001", "ACCEPTED", "")
        check("a decided id cannot be decided twice", word == "ERROR",
              message)

        word, message = approve.decide(proposals_path, decisions_path,
                                       "P-zzzz999999", "ACCEPTED", "")
        check("unknown id errors", word == "ERROR", message)

        pending = approve.list_pending(proposals_path, decisions_path)
        check("nothing left pending", len(pending) == 0,
              f"pending={len(pending)}")

        sound, message = approve.verify_chain(decisions_path)
        check("decisions chain verifies", sound, message)

        with open(memory_path, "rb") as handle:
            after = hashlib.sha256(handle.read()).hexdigest()
        check("approver never touched the memory file", before == after,
              "sha256 unchanged across accept and reject")

    total = 10
    print(f"approve_test: {total - len(failures)}/{total} checks passed"
          if not failures else f"approve_test: FAILURES {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
